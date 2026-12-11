package com.wordflow.app;

import android.util.Base64;
import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;
import com.jcraft.jsch.ChannelExec;
import com.jcraft.jsch.HostKey;
import com.jcraft.jsch.HostKeyRepository;
import com.jcraft.jsch.JSch;
import com.jcraft.jsch.JSchException;
import com.jcraft.jsch.Session;
import com.jcraft.jsch.UserInfo;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.Proxy;
import java.net.URI;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.KeyStore;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.ScheduledFuture;
import java.util.concurrent.TimeUnit;
import org.json.JSONException;
import org.json.JSONObject;

@CapacitorPlugin(name = "WordFlowSync")
public class WordFlowSyncPlugin extends Plugin {
    private static final int CONNECT_TIMEOUT = 15000;
    private static final int SYNC_LIMIT = 64 * 1024 * 1024;
    private final ExecutorService worker = Executors.newSingleThreadExecutor();
    private final ScheduledExecutorService timer = Executors.newSingleThreadScheduledExecutor();

    private KeyStore keyStore() throws Exception {
        KeyStore keys = KeyStore.getInstance("AndroidKeyStore");
        keys.load(null);
        return keys;
    }

    private interface Work { JSObject run() throws Exception; }

    private void submit(PluginCall call, Work work) {
        worker.execute(() -> {
            try {
                call.resolve(work.run());
            } catch (IllegalArgumentException e) {
                call.reject(e.getMessage());
            } catch (Exception e) {
                call.reject("同步连接或设备密钥操作失败，请检查网络、服务器和手机上的 SSH 配置。");
            }
        });
    }

    @PluginMethod public void getProfile(PluginCall call) {
        submit(call, () -> {
            KeyStore keys = keyStore();
            SyncSshProfile profile = new SyncSshProfile(getContext(), keys);
            JSObject result = new JSObject();
            result.put("host", profile.host);
            result.put("port", profile.port);
            result.put("username", profile.username);
            result.put("fingerprint", profile.fingerprint);
            result.put("publicKey", new DeviceSshIdentity(keys).authorizedKey());
            result.put("hasToken", profile.hasToken());
            result.put("configured", profile.isConfigured());
            return result;
        });
    }

    @PluginMethod public void saveProfile(PluginCall call) {
        submit(call, () -> {
            new SyncSshProfile(getContext(), keyStore()).save(call);
            return new JSObject();
        });
    }

    @PluginMethod public void request(PluginCall call) {
        submit(call, () -> {
            URI endpoint = new URI(call.getString("endpoint", ""));
            if (endpoint.getHost() == null || endpoint.getRawUserInfo() != null || endpoint.getRawFragment() != null) {
                throw new IllegalArgumentException("同步地址无效。");
            }
            String method = call.getString("method", "");
            if (!"GET".equals(method) && !"PUT".equals(method) && !"HEAD".equals(method)) {
                throw new IllegalArgumentException("同步请求方法无效。");
            }
            JSObject headers = call.getObject("headers", new JSObject());
            String body = call.getString("body", "");
            if ("https".equalsIgnoreCase(endpoint.getScheme())) {
                return http(endpoint.toURL(), method, headers, headers.optString("Authorization"), body);
            }
            if (!"http".equals(endpoint.getScheme()) || !"127.0.0.1".equals(endpoint.getHost()) ||
                endpoint.getPort() != 18766 || endpoint.getRawQuery() != null ||
                !endpoint.getRawPath().matches("/sync(?:/[a-zA-Z0-9_~-]+)*")) {
                throw new IllegalArgumentException("请使用 HTTPS 同步地址或手机内嵌的 SSH 同步地址。");
            }
            return sshRequest(endpoint.getRawPath(), method, headers, body);
        });
    }

    private JSObject sshRequest(String path, String method, JSObject headers, String body) throws Exception {
        KeyStore keys = keyStore();
        SyncSshProfile profile = new SyncSshProfile(getContext(), keys);
        profile.requireConfigured();
        PinnedHost hostKey = new PinnedHost(profile.fingerprint);
        JSch client = new JSch();
        client.setHostKeyRepository(hostKey);
        client.addIdentity(new DeviceSshIdentity(keys), null);
        Session session = client.getSession(profile.username, profile.host, profile.port);
        try {
            session.setConfig("server_host_key", "ecdsa-sha2-nistp256");
            session.setConfig("StrictHostKeyChecking", "yes");
            session.setConfig("PreferredAuthentications", "publickey");
            session.setConfig("PubkeyAcceptedAlgorithms", "rsa-sha2-512,rsa-sha2-256");
            session.setConfig("kex", "ecdh-sha2-nistp256,diffie-hellman-group14-sha256");
            session.setTimeout(30000);
            try {
                session.connect(CONNECT_TIMEOUT);
            } catch (JSchException e) {
                if (hostKey.mismatch) throw new IllegalArgumentException("服务器主机指纹不匹配，已停止连接。请通过云控制台核对 ECDSA 指纹。");
                if (e.getMessage() != null && e.getMessage().startsWith("Auth fail")) {
                    throw new IllegalArgumentException("SSH 公钥认证失败，请在服务器登记这部手机显示的公钥。");
                }
                throw e;
            }
            if (!profile.hasToken()) {
                if (!"/sync".equals(path)) throw new IllegalArgumentException("此手机公钥仅可同步学习进度。");
                return mobileCommand(session, method, headers.optString("If-Match"), body);
            }
            // An ephemeral loopback listener lives only for this authenticated request.
            int port = session.setPortForwardingL("127.0.0.1", 0, "127.0.0.1", 8766, null, CONNECT_TIMEOUT);
            return http(new URL("http", "127.0.0.1", port, path), method, headers, "Bearer " + profile.readToken(), body);
        } finally {
            session.disconnect();
        }
    }

    private JSObject mobileCommand(Session session, String method, String ifMatch, String body) throws Exception {
        byte[] input = new JSONObject().put("method", method).put("ifMatch", ifMatch).put("body", body)
            .toString().getBytes(StandardCharsets.UTF_8);
        if (input.length > SYNC_LIMIT) throw new IllegalArgumentException("学习快照超过同步服务大小限制。");
        ChannelExec command = (ChannelExec) session.openChannel("exec");
        ScheduledFuture<?> deadline = timer.schedule(session::disconnect, 60, TimeUnit.SECONDS);
        try {
            command.setCommand("wordflow-mobile-sync");
            // JSch sends stdin on its channel thread and emits EOF after the last byte.
            // Reading stdout here concurrently keeps both SSH windows flowing.
            command.setInputStream(new ByteArrayInputStream(input));
            InputStream output = command.getInputStream();
            command.connect(CONNECT_TIMEOUT);
            String reply = readBody(output);
            // SSH stdout EOF can arrive before the exit-status and channel-close packets.
            while (!command.isClosed() && session.isConnected()) Thread.sleep(20);
            if (deadline.isDone()) throw new IllegalArgumentException("手机同步命令超时，请检查服务器上的同步服务。");
            if (command.getExitStatus() != 0) throw new IOException("Remote command unavailable");
            JSONObject parsed = new JSONObject(reply);
            Object status = parsed.get("status"), etag = parsed.get("etag"), response = parsed.get("body");
            if (!(status instanceof Integer) || (int) status < 100 || (int) status > 599 ||
                !(etag instanceof String) || ((String) etag).length() > 128 || !(response instanceof String)) {
                throw new JSONException("Invalid mobile response");
            }
            return new JSObject().put("status", (int) status).put("etag", (String) etag).put("body", (String) response);
        } catch (JSchException | IOException | JSONException e) {
            if (deadline.isDone()) throw new IllegalArgumentException("手机同步命令超时，请检查服务器上的同步服务。");
            throw new IllegalArgumentException("服务器未返回有效的手机同步响应。请检查手机公钥登记和服务器同步命令。");
        } finally {
            deadline.cancel(false);
            command.disconnect();
        }
    }

    private static String readBody(InputStream input) throws IOException {
        ByteArrayOutputStream bytes = new ByteArrayOutputStream();
        byte[] buffer = new byte[8192];
        int count;
        while ((count = input.read(buffer)) != -1) {
            if (count > SYNC_LIMIT - bytes.size()) throw new IllegalArgumentException("服务器响应超出学习快照大小限制。");
            bytes.write(buffer, 0, count);
        }
        return new String(bytes.toByteArray(), StandardCharsets.UTF_8);
    }

    private static JSObject http(URL url, String method, JSObject headers, String authorization, String body) throws IOException {
        HttpURLConnection connection = (HttpURLConnection) url.openConnection(Proxy.NO_PROXY);
        try {
            connection.setInstanceFollowRedirects(false);
            connection.setUseCaches(false);
            connection.setConnectTimeout(CONNECT_TIMEOUT);
            connection.setReadTimeout(30000);
            connection.setRequestMethod(method);
            connection.setRequestProperty("Connection", "close");
            connection.setRequestProperty("Authorization", authorization);
            if (headers.has("Accept")) connection.setRequestProperty("Accept", headers.optString("Accept"));
            if (headers.has("If-Match")) connection.setRequestProperty("If-Match", headers.optString("If-Match"));
            if ("PUT".equals(method)) {
                byte[] upload = body.getBytes(StandardCharsets.UTF_8);
                if (upload.length > SYNC_LIMIT) throw new IllegalArgumentException("学习快照超过同步服务大小限制。");
                connection.setRequestProperty("Content-Type", headers.optString("Content-Type", "application/json; charset=utf-8"));
                connection.setDoOutput(true);
                connection.setFixedLengthStreamingMode(upload.length);
                try (OutputStream stream = connection.getOutputStream()) { stream.write(upload); }
            }
            int status = connection.getResponseCode();
            JSObject result = new JSObject();
            result.put("status", status);
            String etag = connection.getHeaderField("ETag");
            result.put("etag", etag == null ? "" : etag);
            String response = "";
            if (!"HEAD".equals(method) && status != 204) {
                try (InputStream input = status >= 400 ? connection.getErrorStream() : connection.getInputStream()) {
                    if (input != null) response = readBody(input);
                }
            }
            result.put("body", response);
            return result;
        } finally {
            connection.disconnect();
        }
    }

    @Override protected void handleOnDestroy() {
        worker.shutdownNow();
        timer.shutdown();
    }

    /** This repository belongs to a single session with an explicitly selected host and pin. */
    private static final class PinnedHost implements HostKeyRepository {
        private final String expected;
        private boolean mismatch;

        PinnedHost(String expected) { this.expected = expected; }
        @Override public int check(String host, byte[] key) {
            try {
                byte[] digest = MessageDigest.getInstance("SHA-256").digest(key);
                String actual = "SHA256:" + Base64.encodeToString(digest, Base64.NO_WRAP | Base64.NO_PADDING);
                mismatch = !expected.equals(actual);
                return mismatch ? CHANGED : OK;
            } catch (NoSuchAlgorithmException e) {
                throw new IllegalStateException(e);
            }
        }
        @Override public void add(HostKey hostkey, UserInfo info) { throw new UnsupportedOperationException(); }
        @Override public void remove(String host, String type) { throw new UnsupportedOperationException(); }
        @Override public void remove(String host, String type, byte[] key) { throw new UnsupportedOperationException(); }
        @Override public String getKnownHostsRepositoryID() { return "WordFlow"; }
        @Override public HostKey[] getHostKey() { return new HostKey[0]; }
        @Override public HostKey[] getHostKey(String host, String type) { return new HostKey[0]; }
    }
}
