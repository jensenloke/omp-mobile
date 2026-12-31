// Features shared by offline fitting and the isolated local model. No phrase
// patterns, executable arguments, paths or decisions live in the featurizer.
const words = new Intl.Segmenter('en', {granularity:'word'})
const numbers = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty'.split(' ')
const quantity = new Map(numbers.map((name,i)=>[name,i]))
function number(token) {
  if (quantity.has(token)) return quantity.get(token)
  if (token && [...token].every(c => c >= '0' && c <= '9')) return Math.min(10000, Number(token))
  return null
}
export function features(text) {
  const tokens=[], amounts=[], keys=new Map()
  const put=(key,value)=>keys.set(key,Math.max(value,keys.get(key)||0))
  const source=text.normalize('NFKC').toLowerCase().replaceAll('’',"'")
  for (const item of words.segment(source)) {
    if (!item.isWordLike) continue
    const n=number(item.segment)
    if (n!=null) amounts.push(n)
    tokens.push(n==null ? item.segment : '#')
  }
  for (let i=0; i<tokens.length; i++) {
    const word=tokens[i]
    put('w '+word,1)
    const s='^'+word+'$'
    for(const len of [3,4]) for(let j=0;j+len<=s.length;j++) put('g '+s.slice(j,j+len),.24)
    if (i) put('b '+tokens[i-1]+' '+word,.65)
    if (i>=2) put('p '+tokens[i-2]+' '+word,.5)
    if (i>=3) put('s '+tokens[i-3]+' '+word,.4)
    if (i<2) put('l '+word,.37)
    if (i+2>=tokens.length) put('r '+word,.45)
  }
  return {keys, amounts}
}

export function project(keys, mapping) {
  const pairs=[]
  let norm=0
  for (const [key,value] of keys) {
    const i=mapping.get(key)
    if (i===undefined) continue
    pairs.push([i,value])
    norm+=value*value
  }
  norm=Math.sqrt(norm)||1
  return pairs.map(([i,v])=>[i,v/norm])
}
