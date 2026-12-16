package org.ompmobile.hex;

import android.app.Activity;
import android.content.ComponentName;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.LocalSocket;
import android.net.LocalSocketAddress;
import android.os.Bundle;
import android.speech.RecognizerIntent;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.List;

/** A foreground Android activity for results only. No mic, network, storage or clipboard permissions. */
public final class Dictate extends Activity {
    private LocalSocket socket;
    private static final int SPEAK = 1;
    private static final String[] APPS = {"ly.anoma.hex.herdrfix", "ly.anoma.hex.preview"};

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        String token = getIntent().getStringExtra("session");
        if (state != null || token == null || !token.matches("[a-f0-9]{48}")) {
            finish();
            return;
        }
        try {
            socket = new LocalSocket();
            socket.connect(new LocalSocketAddress("omp.hex." + token, LocalSocketAddress.Namespace.ABSTRACT));
            int termux = getPackageManager().getApplicationInfo("com.termux", 0).uid;
            if (socket.getPeerCredentials().getUid() != termux) {
                finish();
                return;
            }
            for (String pkg : APPS) {
                ComponentName target = new ComponentName(pkg, "ly.anoma.hex.SpeechRequestActivity");
                try {
                    getPackageManager().getActivityInfo(target, 0);
                } catch (PackageManager.NameNotFoundException disabled) {
                    continue;
                }
                // Only the explicit dictation request may start a microphone UI.
                if (!"org.ompmobile.hex.DICTATE".equals(getIntent().getAction())) {
                    reply("READY " + pkg);
                    return;
                }
                Intent request = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
                    .setComponent(target)
                    .putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                    .putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE, true);
                startActivityForResult(request, SPEAK);
                return;
            }
            reply("DISABLED");
        } catch (IOException | PackageManager.NameNotFoundException | RuntimeException error) {
            reply("ERROR");
        }
    }

    @Override protected void onActivityResult(int code, int result, Intent data) {
        super.onActivityResult(code, result, data);
        List<String> texts = code == SPEAK && result == RESULT_OK && data != null
            ? data.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS) : null;
        String text = texts == null || texts.isEmpty() ? null : texts.get(0);
        reply(text == null || text.trim().isEmpty() ? "CANCEL" :
              text.length() > 8000 ? "LONG" : "TEXT " + text);
    }

    private void reply(String message) {
        try {
            if (socket != null) socket.getOutputStream().write(message.getBytes(StandardCharsets.UTF_8));
        } catch (IOException ignored) {
            // The initiating terminal has closed.
        } finally {
            finish();
        }
    }

    @Override protected void onDestroy() {
        if (socket != null) {
            try { socket.close(); } catch (IOException ignored) {}
        }
        super.onDestroy();
    }
}
