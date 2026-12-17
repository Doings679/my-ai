package com.doings.myai;

import android.app.Activity;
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

    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        setTheme(R.style.AppTheme);
        super.onCreate(savedInstanceState);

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
    public void onBackPressed() {
        if (webView.canGoBack()) {
            webView.goBack();
        } else {
            super.onBackPressed();
        }
    }
}
