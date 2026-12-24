package com.almandoub.lessons;

import android.app.Activity;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.util.Log;
import android.view.View;
import android.view.ViewGroup;
import android.webkit.ConsoleMessage;
import android.webkit.PermissionRequest;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.widget.TextView;

public class MainActivity extends Activity {

    private static final String TAG = "LessonsApp";
    private static final String UPSTREAM = "https://menasafwataa.github.io/Lessons/";

    private WebView web;
    private LocalServer server;
    private FrameLayout root;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        root = new FrameLayout(this);
        root.setBackgroundColor(Color.parseColor("#f3f5fb"));
        setContentView(root);

        SharedPreferences prefs = getSharedPreferences("lessons", MODE_PRIVATE);
        int saved = prefs.getInt("port", 0);
        int[] ports = saved > 0 ? new int[]{saved, 8747, 8748, 8749, 8750} : new int[]{8747, 8748, 8749, 8750};

        try {
            server = new LocalServer(getFilesDir(), new AndroidAssets(getAssets()), UPSTREAM);
            int port = server.start(ports);
            prefs.edit().putInt("port", port).apply();
            Log.i(TAG, "local server on port " + port);
        } catch (Exception e) {
            Log.e(TAG, "server failed", e);
            showFatal("مش قادر أشغّل البرنامج", e.toString());
            return;
        }

        web = new WebView(this);
        web.setBackgroundColor(Color.parseColor("#f3f5fb"));
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setDatabaseEnabled(true);
        s.setUseWideViewPort(true);
        s.setLoadWithOverviewMode(false);
        s.setSupportZoom(false);
        s.setBuiltInZoomControls(false);
        s.setDisplayZoomControls(false);
        s.setCacheMode(WebSettings.LOAD_DEFAULT);
        s.setMediaPlaybackRequiresUserGesture(true);
        if (Build.VERSION.SDK_INT >= 21) {
            s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        }
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);

        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                return handleUrl(request.getUrl());
            }

            @Override
            @SuppressWarnings("deprecation")
            public boolean shouldOverrideUrlLoading(WebView view, String url) {
                return handleUrl(Uri.parse(url));
            }

            @Override
            public void onPageFinished(WebView view, String url) {
                Log.i(TAG, "page finished " + url);
            }
        });

        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onConsoleMessage(ConsoleMessage msg) {
                Log.d(TAG, "js: " + msg.message() + " (" + msg.lineNumber() + ")");
                return true;
            }

            @Override
            public void onPermissionRequest(PermissionRequest request) {
                request.deny();
            }
        });

        web.addJavascriptInterface(new Bridge(), "AndroidApp");

        root.addView(web, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        web.loadUrl("http://127.0.0.1:" + server.getPort() + "/index.html");
    }

    /** حاجات الجهاز اللي الصفحة محتاجاها: المساحة الفاضية، حجم المحتوى، ومسحه. */
    public class Bridge {
        @JavascriptInterface
        public long freeBytes() {
            try {
                return getFilesDir().getUsableSpace();
            } catch (Exception e) {
                return 0;
            }
        }

        @JavascriptInterface
        public long contentBytes() {
            return sizeOf(contentDir(null));
        }

        @JavascriptInterface
        public boolean clearContent(String prefix) {
            deleteTree(contentDir(prefix));
            return true;
        }

        /** نوع الموبايل — للعدّاد بس (مفيش أي بيانات شخصية). */
        @JavascriptInterface
        public String deviceModel() {
            String m = Build.MANUFACTURER == null ? "" : Build.MANUFACTURER;
            String d = Build.MODEL == null ? "" : Build.MODEL;
            String s = (m + " " + d).trim();
            return s.length() > 60 ? s.substring(0, 60) : s;
        }

        @JavascriptInterface
        public String androidVersion() {
            return Build.VERSION.RELEASE + " (SDK " + Build.VERSION.SDK_INT + ")";
        }

        /** منين اتثبّت البرنامج: com.android.vending لو من متجر، وإلا direct. */
        @JavascriptInterface
        public String installer() {
            try {
                String p = getPackageManager().getInstallerPackageName(getPackageName());
                return p == null ? "direct" : p;
            } catch (Exception e) {
                return "direct";
            }
        }

        /** بينزّل نسخة جديدة ويقتح شاشة التثبيت — ومن غير مسح أي بيانات. */
        @JavascriptInterface
        public void installUpdate(final String url) {
            final Activity act = MainActivity.this;
            new Thread(new Runnable() {
                public void run() {
                    try {
                        File out = new File(getCacheDir(), "update.apk");
                        if (out.exists()) out.delete();
                        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
                        c.setInstanceFollowRedirects(true);
                        c.setConnectTimeout(20000);
                        c.setReadTimeout(90000);
                        c.setRequestProperty("User-Agent", "LessonsApp");
                        c.connect();
                        int code = c.getResponseCode();
                        if (code < 200 || code >= 300) throw new Exception("HTTP " + code);
                        InputStream in = c.getInputStream();
                        FileOutputStream fo = new FileOutputStream(out);
                        byte[] buf = new byte[16384];
                        int n;
                        while ((n = in.read(buf)) > 0) fo.write(buf, 0, n);
                        fo.flush();
                        fo.close();
                        in.close();
                        c.disconnect();
                        if (out.length() < 100000) throw new Exception("small file");
                        final Uri uri = Uri.parse("content://" + ApkProvider.AUTHORITY + "/update.apk");
                        act.runOnUiThread(new Runnable() {
                            public void run() {
                                try {
                                    Intent i = new Intent(Intent.ACTION_VIEW);
                                    i.setDataAndType(uri, "application/vnd.android.package-archive");
                                    i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                                    startActivity(i);
                                } catch (Exception e) {
                                    Log.e(TAG, "install intent failed", e);
                                    openInBrowser(url);
                                }
                            }
                        });
                    } catch (Exception e) {
                        Log.e(TAG, "update download failed", e);
                        act.runOnUiThread(new Runnable() {
                            public void run() { openInBrowser(url); }
                        });
                    }
                }
            }).start();
        }

        private void openInBrowser(String url) {
            try {
                startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url)));
            } catch (Exception ignored) {
            }
        }

        private File contentDir(String prefix) {
            File base = new File(getFilesDir(), "content");
            if (prefix == null || prefix.length() == 0) return base;
            if (prefix.contains("..")) return base;
            return new File(base, prefix);
        }

        private long sizeOf(File f) {
            if (f == null || !f.exists()) return 0;
            if (f.isFile()) return f.length();
            long total = 0;
            File[] kids = f.listFiles();
            if (kids == null) return 0;
            for (File k : kids) total += sizeOf(k);
            return total;
        }

        private void deleteTree(File f) {
            if (f == null || !f.exists()) return;
            File[] kids = f.listFiles();
            if (kids != null) {
                for (File k : kids) deleteTree(k);
            }
            f.delete();
        }
    }

    /** Anything that is not our own local server opens in the phone's browser or app. */
    private boolean handleUrl(Uri uri) {
        if (uri == null) return false;
        String scheme = uri.getScheme() == null ? "" : uri.getScheme();
        String host = uri.getHost() == null ? "" : uri.getHost();
        if ("http".equals(scheme) || "https".equals(scheme)) {
            if ("127.0.0.1".equals(host) || "localhost".equals(host)) return false;
            try {
                startActivity(new Intent(Intent.ACTION_VIEW, uri));
            } catch (Exception e) {
                Log.w(TAG, "no app for " + uri);
            }
            return true;
        }
        if ("mailto".equals(scheme) || "tel".equals(scheme) || "whatsapp".equals(scheme)
                || "intent".equals(scheme) || "youtube".equals(scheme) || "vnd.youtube".equals(scheme)) {
            try {
                startActivity(new Intent(Intent.ACTION_VIEW, uri));
            } catch (Exception e) {
                Log.w(TAG, "no app for " + uri);
            }
            return true;
        }
        return false;
    }

    @Override
    public void onBackPressed() {
        if (web != null && web.canGoBack()) {
            web.goBack();
            return;
        }
        super.onBackPressed();
    }

    @Override
    protected void onPause() {
        super.onPause();
        if (web != null) web.onPause();
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (web != null) web.onResume();
    }

    @Override
    protected void onDestroy() {
        if (server != null) server.stop();
        if (web != null) {
            try {
                root.removeView(web);
                web.destroy();
            } catch (Exception ignored) {
            }
            web = null;
        }
        super.onDestroy();
    }

    private void showFatal(String title, String detail) {
        TextView tv = new TextView(this);
        tv.setText(title + "\n\n" + detail);
        tv.setTextColor(Color.parseColor("#111827"));
        tv.setTextSize(16);
        tv.setPadding(48, 160, 48, 48);
        root.addView(tv, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
    }
}
