"""Join private live benchmark snapshots. Run from the lab root with Python 3.10+.

Inputs are read-only. Never enumerate other splits, logs, job lists or answer keys.
Only telemetry.json contains aggregates. profiles.json stays in the private lab.
"""
from collections import Counter, defaultdict
from functools import lru_cache
import json
from math import ceil, isfinite
from pathlib import Path
from statistics import median

BASE = Path('scale')
LABELS = set(('battery storage memory model android find read recent installed appcount '
              'chipset sdk largest contains filecount biggest photoinfo photocount version '
              'permissions device files photos apps').split())


def records(name, issues, split='live'):
    """Keep incomplete snapshots visible and never pick one of two records for the same j."""
    path = BASE / (split + '-' + name + '.jsonl')
    rows = defaultdict(list)
    if not path.exists():
        issues[name + '_file_missing'] += 1
        return rows
    for line in path.read_bytes().splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            if not isinstance(row, dict) or type(row.get('j')) is not int:
                raise ValueError()
            rows[row['j']].append(row)
        except (UnicodeError, ValueError):
            issues[name + '_invalid_lines'] += 1
    return rows


def num(text):
    try:
        value = float(text)
        return int(value) if value.is_integer() else value if isfinite(value) else None
    except (TypeError, ValueError):
        return None


def fields(line, names):
    return {key: num(value) for token in line.split() for key, _, value in [token.partition('=')]
            if key in names.split()}


def raw_kind(text):
    text = text.strip()
    if not text:
        return 'empty'
    if text.count('<function=') > 1 or text.count('<tool_call>') > 1:
        return 'multiple_tool_blocks'
    if '<tool_call>' in text:
        return 'outer_closed' if '</tool_call>' in text else 'outer_unclosed'
    if any(s in text for s in ('<function=', '</function>', '</tool_call>', '<parameter=')):
        return 'other_tool_markup'
    if text in ('skip', 'SKIP'):
        return 'skip'
    if text.lower().strip('.,!') == 'skip':
        return 'skip_variant'
    return 'decision_name' if text in LABELS else 'other_text'


def server(lines, issues):
    """Use the log's request markers as boundaries, including failed generations."""
    logs, engine, current, raw = [], {}, None, None

    def finish():
        if raw is not None:
            current['raw_kind'] = raw_kind('\n'.join(raw))

    for line in lines:
        if line.startswith('request from probe, '):
            finish()
            pieces = line.split()
            current = {'log_index': len(logs), 'logged_messages': num(pieces[3]) if len(pieces) > 3 else None,
                       'logged_limit': num(pieces[6]) if len(pieces) > 6 else None}
            logs.append(current)
            raw = None
        elif line.startswith('VK_ENGINE_READY '):
            if engine:
                issues['multiple_engine_ready'] += 1
            engine = fields(line, 'rss_mb swap_mb max_ctx cache_mb')
        elif current is None:
            if line.startswith(('VK_CHAT_', 'answered probe, ', 'raw ')):
                issues['log_without_header'] += 1
        elif line.startswith(('VK_CHAT_PROFILE ', 'VK_CHAT_DONE ')):
            key = 'profile' if line.startswith('VK_CHAT_PROFILE ') else 'done'
            if key in current:
                current['conflict'] = True
            current[key] = True
            current.update(fields(line, 'load_ms prefill_ms prefill_tokens prefix_reused prefill_tps '
                                        'prefill_expert_loads generated decode_ms'))
        elif line.startswith('raw '):
            if raw is not None:
                current['conflict'] = True
            pieces = line.split(maxsplit=2)
            current['raw_count'] = num(pieces[1]) if len(pieces) > 1 else None
            raw = [pieces[2] if len(pieces) > 2 else '']
        elif line.startswith('answered probe, '):
            finish()
            raw = None
            pieces = line.split()
            current['answered_count'] = num(pieces[2]) if len(pieces) > 2 else None
            current['answered_finish'] = pieces[-1] if pieces[-1] in ('stop', 'length', 'tool_calls') else 'unknown'
        elif line.startswith(('VK_CHAT_ERROR', 'engine: ')):
            current['engine_error'] = True
        elif raw is not None:
            raw.append(line)
    finish()
    return logs, engine


def estimate(text):
    narrow = sum(ord(c) < 0x250 or 0x2000 <= ord(c) < 0x2e80 for c in text)
    return (narrow + 2) // 3 + len(text) - narrow + 8


def describe(trace):
    """Replay ConnectServer and ChatContext's estimated prompt budget for these payloads."""
    body = trace.get('body') or {}
    messages, tools = body.get('messages', []), body.get('tools', [])
    limit = body.get('max_tokens')
    out = {'http': trace.get('status'), 'limit': limit, 'messages': len(messages),
           'schemas': len(tools)}
    result = trace.get('reply') or {}
    choices = result.get('choices') or []
    if choices:
        reason = choices[0].get('finish_reason')
        out['finish'] = reason if reason in ('stop', 'length', 'tool_calls') else 'other'
    out['completion_tokens'] = (result.get('usage') or {}).get('completion_tokens')
    if not messages or not isinstance(limit, int) or messages[0].get('role') != 'system':
        return out
    texts = [m.get('content', '') for m in messages]
    if not all(isinstance(t, str) for t in texts):
        return out
    # ConnectTools.prepare adds a newline, the 273-character automatic tool guide,
    # then one compact function schema and a newline for each available function.
    if tools:
        if body.get('tool_choice') != 'auto':
            return out
        texts[0] += '\n' + 'x' * 273 + ''.join(
            json.dumps(tool['function'], ensure_ascii=False, separators=(',', ':')) + '\n'
            for tool in tools)
    budget = (4096 - limit if tools else min(1792, 4096 - limit)) - 64
    costs = [estimate(t) for t in texts]
    out.update(prompt_budget=budget, estimate=sum(costs), estimated_spare=budget - sum(costs))
    return out


def compatible(call, log):
    """Rejected 4xx requests never reach ConnectServer's generation marker."""
    http = call.get('http')
    if http and 400 <= http < 500:
        return False
    if http and http >= 500 and log.get('answered_finish'):
        return False
    if http == 500 and log.get('engine_error'):
        return False
    for client, server_key in [('limit', 'logged_limit'), ('finish', 'answered_finish'),
                               ('completion_tokens', 'answered_count'), ('completion_tokens', 'raw_count')]:
        if call.get(client) is not None and log.get(server_key) is not None and call[client] != log[server_key]:
            return False
    return not (call.get('messages') and log.get('logged_messages', 0) and
                log['logged_messages'] > call['messages'])


def align(calls, logs):
    """All maximum-cardinality ordered matches, withholding uncertain assignments.

    A 400 may have no server request line. A snapshot may end during a call.
    Multiple paths with the same number of matches must agree on a link.
    """
    n, m = len(calls), len(logs)

    @lru_cache(None)
    def best(i, k):
        if i == n or k == m:
            return 0
        return max(best(i + 1, k), best(i, k + 1),
                   1 + best(i + 1, k + 1) if compatible(calls[i], logs[k]) else 0)

    choices = [set() for _ in calls]
    seen, pending = set(), [(0, 0)]
    while pending:
        i, k = pending.pop()
        if (i, k) in seen or i == n:
            continue
        seen.add((i, k))
        target = best(i, k)
        if best(i + 1, k) == target:
            choices[i].add(None)
            pending.append((i + 1, k))
        if k < m:
            if best(i, k + 1) == target:
                pending.append((i, k + 1))
            if compatible(calls[i], logs[k]) and 1 + best(i + 1, k + 1) == target:
                choices[i].add(k)
                pending.append((i + 1, k + 1))
    return choices


def join_block(block, rows, issues):
    path = BASE / block
    if (Path(block).name != block or not block.startswith(('bench-server-','probe-server-'))
            or not block.endswith('.log') or not path.is_file()):
        logs, engine = [], {}
        issues['block_log_missing'] += 1
    else:
        data = path.read_bytes()
        if data and not data.endswith(b'\n'):
            issues['partial_log_tail'] += 1
            data = data.rpartition(b'\n')[0]
        logs, engine = server(data.decode('utf-8', 'replace').splitlines(), issues)
    calls = [call for row in rows for call in row['calls']]
    # A gap means an unobserved trial may have consumed a log marker.
    ordinals = [call['ordinal'] for call in calls]
    safe = ordinals == list(range(len(calls)))
    if not safe:
        issues['ordinal_gap_or_duplicate'] += 1
    options = align(calls, logs) if safe else []
    linked = 0
    for i, call in enumerate(calls):
        if not safe or len(options[i]) != 1:
            call['link'] = 'ambiguous'
            continue
        index = next(iter(options[i]))
        if index is None:
            call['link'] = 'pre_generation_rejection' if 400 <= (call.get('http') or 0) < 500 else 'missing'
            continue
        log = logs[index]
        if log.get('conflict') or len({log[k] for k in ('answered_count', 'raw_count') if log.get(k) is not None}) > 1:
            call['link'] = 'conflict'
            continue
        linked += 1
        call.update(log)
        complete = all(log.get(k) is not None for k in ('load_ms', 'prefill_ms', 'prefill_tokens', 'decode_ms', 'generated'))
        call['link'] = 'complete' if complete else 'partial'
        if call.get('messages') and log.get('logged_messages'):
            call['dropped_messages'] = call['messages'] - log['logged_messages']
        if engine.get('max_ctx') and log.get('prefill_tokens') is not None and call.get('limit'):
            # A conservative diagnostic only for profiles with no prefix reuse.
            if log.get('prefix_reused') == 0:
                call['ctx_minus_prefill_and_limit'] = engine['max_ctx'] - log['prefill_tokens'] - call['limit']
    issues['unlinked_log_entries'] += len(logs) - linked
    return engine


def summary(values):
    values = sorted(x for x in values if isinstance(x, (int, float)) and isfinite(x))
    if not values:
        return {'n': 0}
    return {'n': len(values), 'min': round(values[0], 3), 'median': round(median(values), 3),
            'p95': round(values[ceil(.95 * len(values)) - 1], 3), 'max': round(values[-1], 3)}


def metrics(rows, keys):
    return {k: s for k in keys.split() if (s := summary(x.get(k) for x in rows))['n']}


def counts(rows, key):
    return dict(sorted(Counter(str(x.get(key)) if x.get(key) is not None else 'missing' for x in rows).items()))


def category(call):
    status = call.get('http')
    if not status:
        return 'no_http_status' if call['trace'] == 'matched' else 'trace_unavailable'
    if status == 200:
        return 'reply' if call.get('finish') else 'reply_missing'
    if status == 500 and call.get('raw_kind') in ('multiple_tool_blocks', 'outer_closed', 'outer_unclosed', 'other_tool_markup'):
        return 'http_500_with_generated_markup'
    if status == 400 and call.get('estimated_spare', 0) < 0 and call.get('schemas'):
        return 'http_400_over_estimated_tool_budget'
    if status == 503 and call.get('engine_error'):
        return 'http_503_logged_engine_error'
    return 'http_' + str(status)


def totals(calls):
    """Only sum a stage across a trial if every constituent Connect call has that field."""
    return {key: sum(c[key] for c in calls)
            for key in ('ms', 'load_ms', 'prefill_ms', 'decode_ms', 'prefill_tokens', 'generated')
            if calls and all(c.get(key) is not None for c in calls)}


def aggregate(rows):
    calls = [c for row in rows for c in row['calls']]
    first = [c for c in calls if c['ordinal'] == 0]
    later = [c for c in calls if c['ordinal'] is not None and c['ordinal'] > 0]
    out = {
        'trials': len(rows), 'calls': len(calls), 'rows_with_calls': sum(bool(r['calls']) for r in rows),
        'row_errors': sum(r['error'] for r in rows),
        'samples': metrics(rows, 'temperature percentage rssKB ms miniMs executionMs'),
        'plugged': counts(rows, 'plugged'), 'http': counts(calls, 'http'),
        'service': counts(calls, 'service'), 'trace': counts(calls, 'trace'), 'link': counts(calls, 'link'),
        'raw_kind': counts(calls, 'raw_kind'), 'finish': counts(calls, 'finish'),
        'call_metrics': metrics(calls, 'ms chars limit messages schemas prompt_budget estimate estimated_spare '
                                'logged_messages dropped_messages ctx_minus_prefill_and_limit load_ms prefill_tokens '
                                'prefix_reused prefill_ms prefill_tps generated decode_ms completion_tokens'),
        'connect_totals_per_calling_trial': metrics([r['connect_totals'] for r in rows],
                                                     'ms load_ms prefill_ms decode_ms prefill_tokens generated'),
        'first_call': {'n': len(first), **metrics(first, 'ms load_ms prefill_ms decode_ms')},
        'later_calls': {'n': len(later), **metrics(later, 'ms load_ms prefill_ms decode_ms')},
        'observed_positive_loads': sum(c.get('load_ms', 0) > 0 for c in calls if c.get('load_ms') is not None),
        'observed_dropped_turn_calls': sum(c.get('dropped_messages', 0) > 0 for c in calls),
        'logged_engine_errors': sum(bool(c.get('engine_error')) for c in calls),
    }
    return out


def profiles(results, requests, issues):
    rows, blocks = {}, defaultdict(list)
    for j, matches in sorted(results.items()):
        if len(matches) != 1:
            issues['duplicate_result_ids'] += 1
            continue
        row = matches[0]
        block, ordinal = row.get('block'), row.get('ordinal')
        if not isinstance(block, str) or not isinstance(row.get('calls'), list):
            issues['invalid_result_shape'] += 1
            continue
        slim = {k: row.get(k) for k in ('j', 'block', 'ordinal', 'mode', 'size', 'style', 'stage', 'start',
                                        'initMs', 'temperature', 'percentage', 'plugged', 'rssKB', 'ms',
                                        'miniMs', 'executionMs')}
        slim.update(error=bool(row.get('error')), calls=[])
        traces = requests.get(j, [])
        if len(traces) != 1:
            reason = 'missing' if not traces else 'duplicate'
        elif traces[0].get('block') != block:
            reason = 'block_mismatch'
        elif not isinstance(traces[0].get('traces'), list) or len(traces[0]['traces']) != len(row['calls']):
            reason = 'count_mismatch'
        else:
            reason = 'matched'
        if reason != 'matched':
            issues['request_' + reason] += 1
        slim['trace'] = reason
        for i, entry in enumerate(row['calls']):
            call = {'ordinal': ordinal + i if type(ordinal) is int else None, 'index': i,
                    'trace': reason, 'ms': entry.get('ms'), 'chars': entry.get('chars')}
            if reason == 'matched':
                trace = traces[0]['traces'][i]
                try:
                    body = json.dumps(trace['body'], ensure_ascii=False, separators=(',', ':'))
                    if len(body.encode('utf-16-le')) // 2 != call['chars']:
                        issues['payload_length_mismatch'] += 1
                        call['trace'] = 'payload_length_mismatch'
                    else:
                        call.update(describe(trace))
                except (UnicodeError, AttributeError, KeyError, TypeError, ValueError):
                    issues['invalid_trace'] += 1
                    call['trace'] = 'invalid'
            slim['calls'].append(call)
        blocks[block].append(slim)
        rows[j] = slim
    issues['orphan_request_ids'] += len(requests.keys() - results.keys())
    resources = []
    for block, members in blocks.items():
        engine = join_block(block, members, issues)
        resources.append({'initMs': members[0].get('initMs'), **engine})
        for row in members:
            for call in row['calls']:
                call['service'] = category(call)
            row['connect_totals'] = totals(row['calls'])
    return rows, resources


def analyze():
    issues = Counter()
    results, requests = records('results', issues), records('requests', issues)
    linked, resources = profiles(results, requests, issues)
    rows = list(linked.values())
    groups = defaultdict(list)
    for row in rows:
        groups[row['style'], str(row['size']), row['mode']].append(row)
    by_style = {}
    for (style, size, mode), group in groups.items():
        by_style.setdefault(style, {}).setdefault(size, {})[mode] = aggregate(group)
    samples = [r for r in rows if r.get('percentage') is not None]
    battery = {'n': len(samples), 'plugged': counts(samples, 'plugged')}
    if samples:
        first, last = samples[0], samples[-1]
        battery.update(first_pct=first['percentage'], last_pct=last['percentage'],
                       change_points=last['percentage'] - first['percentage'])
        if first.get('start') and last.get('start'):
            battery['span_seconds'] = (last['start'] - first['start']) / 1000
    snapshot = {
        'scope': 'live only, by_style.full holds primary trials. Other styles are decision-only probes.',
        'snapshot': {'results': len(results), 'request_rows': len(requests), 'blocks': len(resources),
                     'missing_result_indices_to_last': max(results, default=-1) + 1 - len(results),
                     'issues': {k: v for k, v in sorted(issues.items()) if v}},
        'whole_phone_pretrial': battery,
        'per_process': metrics(resources, 'initMs rss_mb swap_mb max_ctx cache_mb'),
        'all_styles_diagnostics': aggregate(rows),
        'by_style': by_style,
        'notes': [
            'Rows and calls are separate denominators. A two-step routing trial can have two Connect calls.',
            'Connect totals sum across all calls in a trial. Each field requires that field for every call.',
            'Metrics list n, min, median, nearest-rank p95 and max. Missing fields are excluded per metric.',
            'First call means Connect ordinal zero in a fresh probe process. Positive load_ms is measured separately.',
            'Engine memory is VK_ENGINE_READY only. rssKB is the Node process high-water mark at the trial boundary.',
            'Temperature is battery Celsius. Percentage and plug state are whole-phone samples before each trial.',
            'No current or voltage series was recorded. Energy per method cannot be inferred.',
            'prompt_budget and estimate follow the Connect text and automatic-tool paths. They are estimates.',
            'ctx_minus_prefill_and_limit uses measured prefill with no prefix reuse and the logged engine limit.',
            'HTTP errors are observed statuses. Raw markup and estimated over-budget flags are diagnostic associations.',
            'No error body was retained. Missing and ambiguous joins never receive another call’s timing.',
        ],
    }
    return linked, snapshot


if __name__ == '__main__':
    profiles_by_j, report = analyze()
    for name, data in [('profiles', profiles_by_j), ('telemetry', report)]:
        (BASE / (name + '.json')).write_text(json.dumps(data, indent=2, allow_nan=False) + '\n')
    print(json.dumps(report['snapshot']))
    print(json.dumps({key: report['all_styles_diagnostics'][key] for key in ['trials', 'calls', 'link', 'http', 'service']}))
