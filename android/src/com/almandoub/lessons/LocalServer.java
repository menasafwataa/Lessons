package com.almandoub.lessons;

import java.io.BufferedInputStream;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.ServerSocket;
import java.net.Socket;
import java.net.URL;
import java.net.URLDecoder;
import java.net.URLEncoder;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.zip.GZIPInputStream;

/**
 * Serves the bundled web app from APK assets on 127.0.0.1 and caches every
 * content file on the device. Content that is already on the device is served
 * from disk (works offline); content that is not is fetched once, saved, and
 * served from then on.
 */
public class LocalServer {

    public interface AssetSource {
        /** Returns the asset stream, or null when the asset does not exist. */
        InputStream open(String path) throws IOException;
    }

    private static final long REVALIDATE_MS = 6L * 60L * 60L * 1000L; // 6h

    private final File cacheDir;
    private final AssetSource assets;
    private final String upstreamBase;
    private final ExecutorService pool = Executors.newFixedThreadPool(8);
    private final Map<String, Long> lastCheck = new ConcurrentHashMap<String, Long>();
    private ServerSocket serverSocket;
    private int port = -1;
    private volatile boolean running = false;

    public LocalServer(File cacheDir, AssetSource assets, String upstreamBase) {
        this.cacheDir = cacheDir;
        this.assets = assets;
        this.upstreamBase = upstreamBase.endsWith("/") ? upstreamBase : upstreamBase + "/";
        if (!cacheDir.exists()) cacheDir.mkdirs();
    }

    public int start(int[] preferredPorts) throws IOException {
        InetAddress loop = InetAddress.getByName("127.0.0.1");
        if (preferredPorts != null) {
            for (int p : preferredPorts) {
                if (p <= 0) continue;
                try {
                    ServerSocket ss = new ServerSocket();
                    ss.setReuseAddress(true);
                    ss.bind(new InetSocketAddress(loop, p), 64);
                    serverSocket = ss;
                    port = p;
                    break;
                } catch (IOException ignored) {
                }
            }
        }
        if (serverSocket == null) {
            serverSocket = new ServerSocket(0, 64, loop);
            port = serverSocket.getLocalPort();
        }
        running = true;
        Thread t = new Thread(new Runnable() {
            public void run() { acceptLoop(); }
        }, "lessons-http");
        t.setDaemon(true);
        t.start();
        return port;
    }

    public int getPort() { return port; }

    public void stop() {
        running = false;
        try { if (serverSocket != null) serverSocket.close(); } catch (IOException ignored) { }
        pool.shutdownNow();
    }

    private void acceptLoop() {
        while (running) {
            try {
                final Socket s = serverSocket.accept();
                pool.execute(new Runnable() {
                    public void run() { handle(s); }
                });
            } catch (IOException e) {
                if (!running) return;
            } catch (Exception ignored) {
            }
        }
    }

    private void handle(Socket sock) {
        try {
            InputStream in = new BufferedInputStream(sock.getInputStream());
            OutputStream out = new java.io.BufferedOutputStream(sock.getOutputStream());
            String requestLine = readLine(in);
            if (requestLine == null) { close(sock); return; }
            String[] parts = requestLine.split(" ");
            if (parts.length < 2) { close(sock); return; }
            String method = parts[0].toUpperCase();
            String target = parts[1];
            int guard = 0;
            while (true) {
                String line = readLine(in);
                if (line == null || line.length() == 0) break;
                if (++guard > 200) break;
            }
            String path = target;
            String query = "";
            int qi = target.indexOf('?');
            if (qi >= 0) { path = target.substring(0, qi); query = target.substring(qi + 1); }
            try { path = URLDecoder.decode(path, "UTF-8"); } catch (Exception ignored) { }
            route(out, method, path, query);
            out.flush();
        } catch (Exception e) {
            // client went away, or a bad request: nothing to do
        } finally {
            close(sock);
        }
    }

    private void route(OutputStream out, String method, String path, String query) throws IOException {
        if ("/__dl/ping".equals(path)) {
            send(out, method, 200, "text/plain; charset=utf-8", "ok".getBytes("UTF-8"), null);
            return;
        }
        if ("/__dl/size".equals(path)) {
            String prefix = param(query, "p");
            long bytes = 0;
            File base = prefix == null || prefix.length() == 0 ? cacheDir : new File(cacheDir, prefix);
            bytes = sizeOf(base);
            String body = "{\"bytes\":" + bytes + "}";
            send(out, method, 200, "application/json; charset=utf-8", body.getBytes("UTF-8"), null);
            return;
        }
        if (path.startsWith("/content/")) {
            serveContent(out, method, path.substring("/content/".length()), query);
            return;
        }
        serveAsset(out, method, path);
    }

    private void serveAsset(OutputStream out, String method, String path) throws IOException {
        String rel = "/".equals(path) || path.length() == 0 ? "index.html" : path.substring(1);
        if (!safe(rel)) { notFound(out, method); return; }
        InputStream in = null;
        try { in = assets.open("www/" + rel); } catch (IOException ignored) { }
        if (in == null) { notFound(out, method); return; }
        byte[] data = readAll(in);
        send(out, method, 200, mime(rel), data, "Cache-Control: no-cache\r\n");
    }

    private void serveContent(OutputStream out, String method, String rel, String query) throws IOException {
        if (!safe(rel)) { notFound(out, method); return; }
        File f = new File(cacheDir, rel);
        // fresh=1: بنحاول نجيب الفهرس من الموقع بسرعة. لو النت بطيء أو مقطوع،
        // بنرد بالنسخة المحلية فورًا — الشاشة ما بتستناش النت.
        if ("index.json".equals(rel) && query != null && query.indexOf("fresh=1") >= 0) {
            byte[] local = f.isFile() ? readFile(f) : bundledIndex();
            Fetched quick = fetch(rel, 2500, 6000);
            if (quick.status == 200 && quick.data != null && isNewerIndex(quick.data, local)) {
                writeFile(f, quick.data);
                lastCheck.put(rel, System.currentTimeMillis());
                send(out, method, 200, "application/json; charset=utf-8", quick.data,
                        "Cache-Control: no-store\r\nX-Content-Cache: fresh\r\n");
                return;
            }
            if (local != null) {
                send(out, method, 200, "application/json; charset=utf-8", local,
                        "Cache-Control: no-store\r\nX-Content-Cache: local\r\n");
                return;
            }
        }
        if (f.isFile()) {
            byte[] data = readFile(f);
            send(out, method, 200, mime(rel), data, "Cache-Control: no-store\r\nX-Content-Cache: hit\r\n");
            maybeRefresh(rel, f, data);
            return;
        }
        if ("index.json".equals(rel)) {
            InputStream in = null;
            try { in = assets.open("www/content/index.json"); } catch (IOException ignored) { }
            if (in != null) {
                byte[] data = readAll(in);
                send(out, method, 200, mime(rel), data, "Cache-Control: no-store\r\nX-Content-Cache: bundled\r\n");
                pool.execute(new Runnable() {
                    public void run() { refresh("index.json", new File(cacheDir, "index.json")); }
                });
                return;
            }
        }
        if ("HEAD".equals(method)) { notFound(out, method); return; }
        Fetched got = fetch(rel);
        if (got.status == 200 && got.data != null) {
            writeFile(f, got.data);
            lastCheck.put(rel, System.currentTimeMillis());
            send(out, method, 200, mime(rel), got.data, "Cache-Control: no-store\r\nX-Content-Cache: miss\r\n");
        } else if (got.status == 404 || got.status == 403 || got.status == 410) {
            // الملف مش موجود في الأصل — بنقول للبرنامج إنه مش موجود بدل ما نعلق
            notFound(out, method);
        } else {
            String body = "{\"error\":\"offline\"}";
            send(out, method, 503, "application/json; charset=utf-8", body.getBytes("UTF-8"), "Cache-Control: no-store\r\n");
        }
    }

    /** Keeps a cached file fresh in the background, at most every 6 hours per path. */
    private void maybeRefresh(final String rel, final File f, final byte[] current) {
        Long last = lastCheck.get(rel);
        long now = System.currentTimeMillis();
        if (last != null && now - last < REVALIDATE_MS) return;
        lastCheck.put(rel, now);
        final byte[] snapshot = current;
        pool.execute(new Runnable() {
            public void run() {
                Fetched fresh = fetch(rel);
                if (fresh.status != 200 || fresh.data == null) return;
                if (fresh.data.length == snapshot.length && java.util.Arrays.equals(fresh.data, snapshot)) return;
                if ("index.json".equals(rel) && !isNewerIndex(fresh.data, snapshot)) return; // مفيش رجوع لنسخة أقدم
                writeFile(f, fresh.data);
            }
        });
    }

    private void refresh(String rel, File f) {
        Fetched fresh = fetch(rel);
        if (fresh.status != 200 || fresh.data == null) return;
        if ("index.json".equals(rel)) {
            byte[] cur = null;
            try { cur = f.isFile() ? readFile(f) : bundledIndex(); } catch (IOException ignored) { }
            if (!isNewerIndex(fresh.data, cur)) return;   // مفيش رجوع لنسخة أقدم
        }
        writeFile(f, fresh.data);
    }

    private byte[] bundledIndex() {
        InputStream in = null;
        try { in = assets.open("www/content/index.json"); } catch (IOException ignored) { }
        if (in == null) return null;
        try { return readAll(in); } catch (IOException e) { return null; }
    }

    /** هل النسخة الجديدة أحدث من المحلية؟ تاريخ التوليد + عدد الصفوف والمواد الموصوفة. */
    static boolean isNewerIndex(byte[] fresh, byte[] cur) {
        if (fresh == null || fresh.length == 0) return false;
        if (cur == null || cur.length == 0) return true;
        String a = new String(fresh, java.nio.charset.StandardCharsets.UTF_8);
        String b = new String(cur, java.nio.charset.StandardCharsets.UTF_8);
        String da = jsonString(a, "generated_at");
        String db = jsonString(b, "generated_at");
        if (da != null && db != null && da.compareTo(db) < 0) return false;
        return countOf(a, "\"lessons\":") >= countOf(b, "\"lessons\":");
    }

    private static String jsonString(String json, String key) {
        int i = json.indexOf("\"" + key + "\":");
        if (i < 0) return null;
        int q1 = json.indexOf('"', i + key.length() + 3);
        if (q1 < 0) return null;
        int q2 = json.indexOf('"', q1 + 1);
        if (q2 < 0) return null;
        return json.substring(q1 + 1, q2);
    }

    private static int countOf(String hay, String needle) {
        int n = 0, i = 0;
        while ((i = hay.indexOf(needle, i)) >= 0) { n++; i += needle.length(); }
        return n;
    }

    private static final class Fetched {
        final byte[] data;
        final int status;
        Fetched(byte[] data, int status) { this.data = data; this.status = status; }
    }

    private Fetched fetch(String rel) {
        return fetch(rel, 15000, 45000);
    }

    private Fetched fetch(String rel, int connectMs, int readMs) {
        HttpURLConnection conn = null;
        try {
            String encoded = encodePath(rel);
            URL url = new URL(upstreamBase + "content/" + encoded);
            conn = (HttpURLConnection) url.openConnection();
            conn.setConnectTimeout(connectMs);
            conn.setReadTimeout(readMs);
            conn.setInstanceFollowRedirects(true);
            conn.setRequestProperty("User-Agent", "LessonsAndroid/1.0");
            conn.setRequestProperty("Accept-Encoding", "gzip");
            int code = conn.getResponseCode();
            if (code != 200) return new Fetched(null, code);
            InputStream in = conn.getInputStream();
            if ("gzip".equalsIgnoreCase(conn.getContentEncoding())) {
                in = new GZIPInputStream(in);
            }
            return new Fetched(readAll(in), 200);
        } catch (Exception e) {
            return new Fetched(null, -1);
        } finally {
            if (conn != null) conn.disconnect();
        }
    }

    private static String encodePath(String rel) {
        StringBuilder sb = new StringBuilder();
        String[] segs = rel.split("/");
        for (int i = 0; i < segs.length; i++) {
            if (i > 0) sb.append('/');
            try { sb.append(URLEncoder.encode(segs[i], "UTF-8").replace("+", "%20")); }
            catch (Exception e) { sb.append(segs[i]); }
        }
        return sb.toString();
    }

    private static boolean safe(String rel) {
        if (rel == null || rel.length() == 0) return false;
        if (rel.startsWith("/") || rel.indexOf('\\') >= 0 || rel.indexOf('\0') >= 0) return false;
        String[] segs = rel.split("/");
        for (String s : segs) {
            if ("..".equals(s) || ".".equals(s)) return false;
        }
        return true;
    }

    private static long sizeOf(File base) {
        if (base == null || !base.exists()) return 0;
        if (base.isFile()) return base.length();
        long total = 0;
        File[] kids = base.listFiles();
        if (kids == null) return 0;
        for (File k : kids) total += sizeOf(k);
        return total;
    }

    private static String param(String query, String name) {
        if (query == null) return null;
        for (String part : query.split("&")) {
            int i = part.indexOf('=');
            String k = i >= 0 ? part.substring(0, i) : part;
            if (!name.equals(k)) continue;
            try { return i >= 0 ? URLDecoder.decode(part.substring(i + 1), "UTF-8") : ""; }
            catch (Exception e) { return null; }
        }
        return null;
    }

    private static String mime(String path) {
        String p = path.toLowerCase();
        if (p.endsWith(".json")) return "application/json; charset=utf-8";
        if (p.endsWith(".html")) return "text/html; charset=utf-8";
        if (p.endsWith(".js")) return "application/javascript; charset=utf-8";
        if (p.endsWith(".css")) return "text/css; charset=utf-8";
        if (p.endsWith(".svg")) return "image/svg+xml";
        if (p.endsWith(".png")) return "image/png";
        if (p.endsWith(".jpg") || p.endsWith(".jpeg")) return "image/jpeg";
        if (p.endsWith(".webp")) return "image/webp";
        if (p.endsWith(".mp4")) return "video/mp4";
        if (p.endsWith(".webmanifest")) return "application/manifest+json; charset=utf-8";
        if (p.endsWith(".woff2")) return "font/woff2";
        if (p.endsWith(".woff")) return "font/woff";
        if (p.endsWith(".ttf")) return "font/ttf";
        return "application/octet-stream";
    }

    private static void send(OutputStream out, String method, int code, String type, byte[] body, String extraHeaders) throws IOException {
        StringBuilder sb = new StringBuilder();
        sb.append("HTTP/1.1 ").append(code).append(' ').append(reason(code)).append("\r\n");
        sb.append("Content-Type: ").append(type).append("\r\n");
        sb.append("Content-Length: ").append(body == null ? 0 : body.length).append("\r\n");
        sb.append("Connection: close\r\n");
        if (extraHeaders != null) sb.append(extraHeaders);
        sb.append("\r\n");
        out.write(sb.toString().getBytes("UTF-8"));
        if (!"HEAD".equals(method) && body != null && body.length > 0) out.write(body);
        out.flush();
    }

    private static void notFound(OutputStream out, String method) throws IOException {
        byte[] body = "not found".getBytes("UTF-8");
        send(out, method, 404, "text/plain; charset=utf-8", body, null);
    }

    private static String reason(int code) {
        if (code == 200) return "OK";
        if (code == 404) return "Not Found";
        if (code == 503) return "Service Unavailable";
        return "OK";
    }

    private static String readLine(InputStream in) throws IOException {
        ByteArrayOutputStream buf = new ByteArrayOutputStream();
        int c;
        while ((c = in.read()) != -1) {
            if (c == '\n') break;
            if (c != '\r') buf.write(c);
            if (buf.size() > 8192) break;
        }
        if (c == -1 && buf.size() == 0) return null;
        return new String(buf.toByteArray(), "UTF-8");
    }

    private static byte[] readAll(InputStream in) throws IOException {
        try {
            ByteArrayOutputStream buf = new ByteArrayOutputStream(65536);
            byte[] chunk = new byte[16384];
            int n;
            while ((n = in.read(chunk)) > 0) buf.write(chunk, 0, n);
            return buf.toByteArray();
        } finally {
            try { in.close(); } catch (IOException ignored) { }
        }
    }

    private static byte[] readFile(File f) throws IOException {
        InputStream in = new java.io.FileInputStream(f);
        return readAll(in);
    }

    private static void writeFile(File f, byte[] data) {
        File parent = f.getParentFile();
        if (parent != null && !parent.exists()) parent.mkdirs();
        File tmp = new File(f.getPath() + ".tmp");
        FileOutputStream fos = null;
        try {
            fos = new FileOutputStream(tmp);
            fos.write(data);
            fos.flush();
            fos.close();
            fos = null;
            if (f.exists()) f.delete();
            if (!tmp.renameTo(f)) {
                // rename can fail on some filesystems: fall back to a direct write
                FileOutputStream direct = new FileOutputStream(f);
                direct.write(data);
                direct.close();
                tmp.delete();
            }
        } catch (Exception e) {
            tmp.delete();
        } finally {
            if (fos != null) { try { fos.close(); } catch (IOException ignored) { } }
        }
    }

    private static void close(Socket s) {
        try { s.close(); } catch (IOException ignored) { }
    }
}
