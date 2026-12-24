package com.doings.myai;

import android.app.Activity;
import android.Manifest;
import android.content.pm.PackageManager;
import android.os.Handler;
import android.os.Looper;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.speech.RecognitionListener;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import java.util.ArrayList;
import java.util.Locale;
import android.content.ContentValues;
import android.content.Intent;
import android.content.ClipboardManager;
import android.content.ClipData;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.provider.MediaStore;
import android.util.Base64;
import org.json.JSONObject;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;
import java.io.File;
import java.io.FileOutputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;

public class MainActivity extends Activity {
    private WebView webView;
    private ValueCallback<Uri[]> filePathCallback;
    private static final int FILE_CHOOSER_RESULT_CODE = 1001;
    private static final int AUDIO_PERMISSION_REQUEST_CODE = 2001;
    private SpeechRecognizer speechRecognizer;
    private TextToSpeech textToSpeech;
    private boolean ttsReady = false;
    private boolean pendingSpeechStart = false;
    private boolean voiceSessionActive = false;
    private boolean voicePaused = false;
    private int voiceRetryCount = 0;
    private final Handler mainHandler = new Handler(Looper.getMainLooper());
    private final Runnable voiceRestartTask = () -> {
        if (voiceSessionActive && !voicePaused) {
            beginSpeechRecognition();
        }
    };

    public class AndroidBridge {
        @JavascriptInterface
        public void saveImage(String base64Data, String mimeType) {
            try {
                byte[] bytes = Base64.decode(base64Data, Base64.DEFAULT);
                String ext = mimeType != null && mimeType.contains("jpeg") ? "jpg" : "png";
                String fileName = "DLX_" + System.currentTimeMillis() + "." + ext;

                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                    ContentValues values = new ContentValues();
                    values.put(MediaStore.Images.Media.DISPLAY_NAME, fileName);
                    values.put(MediaStore.Images.Media.MIME_TYPE, mimeType != null ? mimeType : "image/png");
                    values.put(MediaStore.Images.Media.RELATIVE_PATH, Environment.DIRECTORY_PICTURES + "/DL_X");
                    Uri uri = getContentResolver().insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, values);
                    if (uri != null) {
                        try (OutputStream out = getContentResolver().openOutputStream(uri)) {
                            out.write(bytes);
                        }
                    }
                } else {
                    File dir = new File(Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_PICTURES), "DL_X");
                    if (!dir.exists()) dir.mkdirs();
                    File file = new File(dir, fileName);
                    try (FileOutputStream out = new FileOutputStream(file)) {
                        out.write(bytes);
                    }
                }
                runOnUiThread(() -> Toast.makeText(MainActivity.this, "Saved to Pictures/DL_X!", Toast.LENGTH_SHORT).show());
            } catch (Exception e) {
                runOnUiThread(() -> Toast.makeText(MainActivity.this, "Save failed: " + e.getMessage(), Toast.LENGTH_SHORT).show());
            }
        }

        @JavascriptInterface
        public void copyText(String text) {
            try {
                ClipboardManager clipboard =
                    (ClipboardManager) getSystemService(CLIPBOARD_SERVICE);

                ClipData clip = ClipData.newPlainText("DL X", text);
                clipboard.setPrimaryClip(clip);

                Toast.makeText(MainActivity.this,
                    "Copied to clipboard!", Toast.LENGTH_SHORT).show();

            } catch (Exception e) {
                Toast.makeText(MainActivity.this,
                    "Copy failed!", Toast.LENGTH_SHORT).show();
            }
        }

        @JavascriptInterface
        public String savePrivateImage(String base64Data, String mimeType) {
            try {
                byte[] bytes = Base64.decode(base64Data, Base64.DEFAULT);
                String ext = mimeType != null && mimeType.contains("jpeg") ? ".jpg" : ".png";
                String fileName = "img_" + Long.toUnsignedString(System.nanoTime()) + ext;

                File dir = new File(getFilesDir(), "dlx_images");
                if (!dir.exists() && !dir.mkdirs()) return "";

                File file = new File(dir, fileName);
                try (FileOutputStream out = new FileOutputStream(file)) {
                    out.write(bytes);
                }
                return fileName;
            } catch (Exception e) {
                android.util.Log.e("DLX", "Private image save failed", e);
                return "";
            }
        }

        @JavascriptInterface
        public String loadPrivateImage(String fileName) {
            try {
                if (fileName == null || !fileName.matches("img_[0-9]+\\.(jpg|png)")) return "";

                File file = new File(new File(getFilesDir(), "dlx_images"), fileName);
                if (!file.isFile()) return "";

                java.io.FileInputStream in = new java.io.FileInputStream(file);
                java.io.ByteArrayOutputStream buffer = new java.io.ByteArrayOutputStream();
                byte[] data = new byte[8192];
                int count;
                while ((count = in.read(data)) != -1) {
                    buffer.write(data, 0, count);
                }
                in.close();
                return Base64.encodeToString(buffer.toByteArray(), Base64.NO_WRAP);
            } catch (Exception e) {
                android.util.Log.e("DLX", "Private image load failed", e);
                return "";
            }
        }

        @JavascriptInterface
        public void saveBackup(String json) {
            try {
                File backupFile = new File(getFilesDir(), "dlx_backup.json");
                try (FileOutputStream out = new FileOutputStream(backupFile)) {
                    out.write(json.getBytes(java.nio.charset.StandardCharsets.UTF_8));
                }
            } catch (Exception e) {
                android.util.Log.e("DLX", "Backup failed", e);
            }
        }

        @JavascriptInterface
        public String loadBackup() {
            try {
                File backupFile = new File(getFilesDir(), "dlx_backup.json");
                if (!backupFile.exists()) return "";

                java.io.FileInputStream in = new java.io.FileInputStream(backupFile);
                java.io.ByteArrayOutputStream buffer = new java.io.ByteArrayOutputStream();
                byte[] data = new byte[4096];
                int count;

                while ((count = in.read(data)) != -1) {
                    buffer.write(data, 0, count);
                }
                in.close();

                return buffer.toString("UTF-8");
            } catch (Exception e) {
                return "";
            }
        }

        @JavascriptInterface
        public void startVoiceRecognition() {
            runOnUiThread(() -> {
                voiceSessionActive = true;
                voicePaused = false;
                voiceRetryCount = 0;
                mainHandler.removeCallbacks(voiceRestartTask);
                beginSpeechRecognition();
            });
        }

        @JavascriptInterface
        public void stopVoiceRecognition() {
            runOnUiThread(() -> stopSpeechRecognition());
        }

        @JavascriptInterface
        public void pauseVoiceRecognition() {
            runOnUiThread(() -> {
                if (!voiceSessionActive || voicePaused) return;
                voicePaused = true;
                mainHandler.removeCallbacks(voiceRestartTask);
                if (speechRecognizer != null) {
                    speechRecognizer.cancel();
                }
                notifyVoiceJavascript("onDLXSpeechStatus", "Paused");
            });
        }

        @JavascriptInterface
        public void resumeVoiceRecognition() {
            runOnUiThread(() -> {
                if (!voiceSessionActive || !voicePaused) return;
                voicePaused = false;
                beginSpeechRecognition();
            });
        }

        @JavascriptInterface
        public void cancelVoiceRecognition() {
            runOnUiThread(() -> {
                voiceSessionActive = false;
                voicePaused = false;
                pendingSpeechStart = false;
                voiceRetryCount = 0;
                mainHandler.removeCallbacks(voiceRestartTask);
                if (speechRecognizer != null) {
                    speechRecognizer.cancel();
                }
                notifyVoiceJavascript("onDLXSpeechCancelled", "");
            });
        }

        @JavascriptInterface
        public void speakText(String text) {
            runOnUiThread(() -> speakResponse(text));
        }

        @JavascriptInterface
        public void stopSpeaking() {
            runOnUiThread(() -> {
                if (textToSpeech != null) {
                    textToSpeech.stop();
                }
            });
        }

    }

    private void notifyVoiceJavascript(String function, String value) {
        if (webView == null) return;

        String quoted = JSONObject.quote(value == null ? "" : value);
        String script = "if (typeof window." + function +
            " === 'function') window." + function + "(" + quoted + ");";

        webView.evaluateJavascript(script, null);
    }

    private void beginSpeechRecognition() {
        if (!voiceSessionActive || voicePaused) return;

        if (!SpeechRecognizer.isRecognitionAvailable(this)) {
            voiceSessionActive = false;
            notifyVoiceJavascript("onDLXSpeechError",
                "Speech recognition is unavailable on this device.");
            return;
        }

        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO)
                != PackageManager.PERMISSION_GRANTED) {
            pendingSpeechStart = true;
            requestPermissions(
                new String[]{Manifest.permission.RECORD_AUDIO},
                AUDIO_PERMISSION_REQUEST_CODE
            );
            return;
        }

        try {
            if (speechRecognizer == null) {
                speechRecognizer = SpeechRecognizer.createSpeechRecognizer(this);

                speechRecognizer.setRecognitionListener(new RecognitionListener() {
                    @Override
                    public void onReadyForSpeech(Bundle params) {
                        if (voiceSessionActive && !voicePaused) {
                            notifyVoiceJavascript("onDLXSpeechStatus", "Listening...");
                        }
                    }

                    @Override
                    public void onBeginningOfSpeech() {
                        if (voiceSessionActive && !voicePaused) {
                            notifyVoiceJavascript("onDLXSpeechStatus", "Hearing you...");
                        }
                    }

                    @Override
                    public void onRmsChanged(float rmsdB) {
                        if (voiceSessionActive && !voicePaused) {
                            notifyVoiceJavascript("onDLXSpeechLevel",
                                Float.toString(rmsdB));
                        }
                    }

                    @Override
                    public void onBufferReceived(byte[] buffer) {}

                    @Override
                    public void onEndOfSpeech() {
                        if (voiceSessionActive && !voicePaused) {
                            notifyVoiceJavascript("onDLXSpeechStatus", "Processing...");
                        }
                    }

                    @Override
                    public void onError(int error) {
                        if (!voiceSessionActive || voicePaused) return;

                        if (error == SpeechRecognizer.ERROR_NO_MATCH
                                || error == SpeechRecognizer.ERROR_SPEECH_TIMEOUT) {
                            voiceRetryCount++;
                            notifyVoiceJavascript("onDLXSpeechStatus", "Listening...");
                            mainHandler.removeCallbacks(voiceRestartTask);
                            mainHandler.postDelayed(voiceRestartTask, 500);
                        } else {
                            voiceSessionActive = false;
                            mainHandler.removeCallbacks(voiceRestartTask);
                            notifyVoiceJavascript("onDLXSpeechError",
                                "Speech recognition error (" + error + "). Please try again.");
                        }
                    }

                    @Override
                    public void onResults(Bundle results) {
                        if (!voiceSessionActive || voicePaused) return;

                        ArrayList<String> matches = results.getStringArrayList(
                            SpeechRecognizer.RESULTS_RECOGNITION
                        );

                        if (matches != null && !matches.isEmpty()) {
                            voiceRetryCount = 0;
                            notifyVoiceJavascript("onDLXSpeechResult", matches.get(0));
                            mainHandler.removeCallbacks(voiceRestartTask);
                            mainHandler.postDelayed(voiceRestartTask, 350);
                        } else {
                            mainHandler.removeCallbacks(voiceRestartTask);
                            mainHandler.postDelayed(voiceRestartTask, 500);
                        }
                    }

                    @Override
                    public void onPartialResults(Bundle partialResults) {
                        if (!voiceSessionActive || voicePaused) return;

                        ArrayList<String> matches = partialResults.getStringArrayList(
                            SpeechRecognizer.RESULTS_RECOGNITION
                        );

                        if (matches != null && !matches.isEmpty()) {
                            notifyVoiceJavascript("onDLXSpeechPartial", matches.get(0));
                        }
                    }

                    @Override
                    public void onEvent(int eventType, Bundle params) {}
                });
            }

            Intent intent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
            intent.putExtra(
                RecognizerIntent.EXTRA_LANGUAGE_MODEL,
                RecognizerIntent.LANGUAGE_MODEL_FREE_FORM
            );
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, Locale.getDefault());
            intent.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true);

            speechRecognizer.startListening(intent);
        } catch (Exception e) {
            voiceSessionActive = false;
            mainHandler.removeCallbacks(voiceRestartTask);
            notifyVoiceJavascript("onDLXSpeechError",
                "Could not start speech recognition: " + e.getMessage());
        }
    }

    private void stopSpeechRecognition() {
        voiceSessionActive = false;
        voicePaused = false;
        pendingSpeechStart = false;
        voiceRetryCount = 0;
        mainHandler.removeCallbacks(voiceRestartTask);

        if (speechRecognizer != null) {
            try {
                speechRecognizer.cancel();
            } catch (Exception ignored) {}
        }
    }

    private void speakResponse(String text) {
        if (text == null || text.trim().isEmpty()) return;

        if (textToSpeech == null || !ttsReady) {
            notifyVoiceJavascript("onDLXSpeechError",
                "Voice output is not ready yet.");
            return;
        }

        textToSpeech.speak(
            text,
            TextToSpeech.QUEUE_FLUSH,
            null,
            "DLX_TTS"
        );
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        setTheme(R.style.AppTheme);
        super.onCreate(savedInstanceState);

        textToSpeech = new TextToSpeech(this, status -> {
            if (status == TextToSpeech.SUCCESS) {
                int result = textToSpeech.setLanguage(Locale.getDefault());
                ttsReady = result != TextToSpeech.LANG_MISSING_DATA
                    && result != TextToSpeech.LANG_NOT_SUPPORTED;

                textToSpeech.setOnUtteranceProgressListener(
                    new UtteranceProgressListener() {
                        @Override
                        public void onStart(String utteranceId) {}

                        @Override
                        public void onDone(String utteranceId) {
                            mainHandler.post(() ->
                                notifyVoiceJavascript("onDLXTtsDone", "done"));
                        }

                        @Override
                        public void onError(String utteranceId) {
                            mainHandler.post(() ->
                                notifyVoiceJavascript("onDLXSpeechError",
                                    "Voice playback failed."));
                        }
                    });
            } else {
                ttsReady = false;
            }
        });

        webView = new WebView(this);
        webView.setBackgroundColor(Color.parseColor("#121212"));
        setContentView(webView);

        WebSettings settings = webView.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setCacheMode(WebSettings.LOAD_DEFAULT);
        settings.setDomStorageEnabled(true);
        settings.setDatabaseEnabled(true);
        settings.setAllowFileAccess(true);
        settings.setAllowUniversalAccessFromFileURLs(true);

        webView.addJavascriptInterface(new AndroidBridge(), "AndroidBridge");
        webView.setWebViewClient(new WebViewClient());
        webView.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback, FileChooserParams params) {
                if (filePathCallback != null) {
                    filePathCallback.onReceiveValue(null);
                }
                filePathCallback = callback;
                Intent intent = params.createIntent();
                try {
                    startActivityForResult(intent, FILE_CHOOSER_RESULT_CODE);
                } catch (Exception e) {
                    filePathCallback = null;
                    return false;
                }
                return true;
            }
        });

        // Wake up Render server silently in the background
        new Thread(() -> {
            try {
                HttpURLConnection conn = (HttpURLConnection) new URL("https://doings-ai.onrender.com/health").openConnection();
                conn.setConnectTimeout(15000);
                conn.getResponseCode();
                conn.disconnect();
            } catch (Exception ignored) {}
        }).start();

        // Load bundled UI instantaneously (works offline and online)
        webView.loadUrl("file:///android_asset/index.html");
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        if (requestCode == FILE_CHOOSER_RESULT_CODE && filePathCallback != null) {
            Uri[] results = WebChromeClient.FileChooserParams.parseResult(resultCode, data);
            filePathCallback.onReceiveValue(results);
            filePathCallback = null;
        } else {
            super.onActivityResult(requestCode, resultCode, data);
        }
    }

    @Override
    public void onRequestPermissionsResult(
            int requestCode, String[] permissions, int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);

        if (requestCode == AUDIO_PERMISSION_REQUEST_CODE) {
            if (grantResults.length > 0
                    && grantResults[0] == PackageManager.PERMISSION_GRANTED) {
                if (pendingSpeechStart) {
                    pendingSpeechStart = false;
                    beginSpeechRecognition();
                }
            } else {
                pendingSpeechStart = false;
                voiceSessionActive = false;
                voicePaused = false;
                mainHandler.removeCallbacks(voiceRestartTask);
                notifyVoiceJavascript("onDLXSpeechError",
                    "Microphone permission was not granted.");
            }
        }
    }

    @Override
    public void onBackPressed() {
        if (webView.canGoBack()) {
            webView.goBack();
        } else {
            super.onBackPressed();
        }
    }

    @Override
    protected void onDestroy() {
        if (speechRecognizer != null) {
            speechRecognizer.cancel();
            speechRecognizer.destroy();
            speechRecognizer = null;
        }

        if (textToSpeech != null) {
            textToSpeech.stop();
            textToSpeech.shutdown();
            textToSpeech = null;
        }

        mainHandler.removeCallbacksAndMessages(null);
        super.onDestroy();
    }
}
