package com.wordflow.app;

import android.content.Context;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.AtomicFile;
import android.util.Base64;
import com.getcapacitor.PluginCall;
import java.io.File;
import java.io.FileNotFoundException;
import java.io.FileOutputStream;
import java.nio.charset.StandardCharsets;
import java.security.KeyStore;
import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;
import org.json.JSONObject;

final class SyncSshProfile {
    private static final String TOKEN_KEY = "wordflow.sync.token.aes";
    private final AtomicFile file;
    private final KeyStore keyStore;
    String host, username, fingerprint;
    int port;
    private String encryptedToken;

    SyncSshProfile(Context context, KeyStore keyStore) throws Exception {
        file = new AtomicFile(new File(context.getNoBackupFilesDir(), "sync-ssh.json"));
        this.keyStore = keyStore;
        JSONObject saved;
        try {
            saved = new JSONObject(new String(file.readFully(), StandardCharsets.UTF_8));
        } catch (FileNotFoundException e) {
            saved = new JSONObject();
        }
        host = saved.optString("host", "");
        port = saved.optInt("port", 22);
        username = saved.optString("username", "");
        fingerprint = saved.optString("fingerprint", "");
        encryptedToken = saved.optString("encryptedToken", "");
    }

    void save(PluginCall call) throws Exception {
        String newHost = call.getString("host", "").trim();
        String newUsername = call.getString("username", "").trim();
        String newPin = call.getString("fingerprint", "").trim();
        int newPort = call.getInt("port", 0);
        validateConnection(newHost, newPort, newUsername, newPin);
        if (!host.equals(newHost) || port != newPort || !username.equals(newUsername) || !fingerprint.equals(newPin)) {
            encryptedToken = "";
        }
        host = newHost;
        username = newUsername;
        fingerprint = newPin;
        port = newPort;
        String newToken = call.getString("token");
        if (newToken != null) {
            newToken = newToken.trim();
            if (newToken.isEmpty()) encryptedToken = "";
            else {
                if (!validToken(newToken)) throw new IllegalArgumentException("同步令牌格式无效。");
                Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
                cipher.init(Cipher.ENCRYPT_MODE, tokenKey());
                cipher.updateAAD(binding());
                encryptedToken = encode(cipher.getIV()) + ":" + encode(cipher.doFinal(newToken.getBytes(StandardCharsets.US_ASCII)));
            }
        }
        byte[] data = new JSONObject().put("host", host).put("port", port).put("username", username)
            .put("fingerprint", fingerprint).put("encryptedToken", encryptedToken).toString().getBytes(StandardCharsets.UTF_8);
        FileOutputStream output = file.startWrite();
        try {
            output.write(data);
            file.finishWrite(output);
        } catch (Exception e) {
            file.failWrite(output);
            throw e;
        }
    }

    boolean isConfigured() {
        try {
            requireConfigured();
            return true;
        } catch (IllegalArgumentException e) {
            return false;
        }
    }

    void requireConfigured() {
        if (host.isEmpty() || username.isEmpty() || fingerprint.isEmpty()) {
            throw new IllegalArgumentException("请先填写并保存 SSH 连接设置。");
        }
        validateConnection(host, port, username, fingerprint);
    }

    private static void validateConnection(String host, int port, String username, String fingerprint) {
        if (!host.matches("[a-zA-Z0-9:.\\-]{1,253}") || port < 1 || port > 65535
            || !username.matches("[a-zA-Z0-9_.-]{1,64}")) {
            throw new IllegalArgumentException("请检查 SSH 主机、端口和用户名。");
        }
        if (!fingerprint.matches("SHA256:[A-Za-z0-9+/]{43}")) {
            throw new IllegalArgumentException("请填写服务器 ECDSA P-256 主机公钥的 SHA256 指纹。");
        }
    }

    static boolean validToken(String value) { return value.matches("[A-Za-z0-9_~-]{32,256}"); }
    boolean hasToken() { return !encryptedToken.isEmpty(); }

    String readToken() throws Exception {
        String[] fields = encryptedToken.split(":", 2);
        Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.DECRYPT_MODE, tokenKey(), new GCMParameterSpec(128, Base64.decode(fields[0], Base64.DEFAULT)));
        cipher.updateAAD(binding());
        return new String(cipher.doFinal(Base64.decode(fields[1], Base64.DEFAULT)), StandardCharsets.US_ASCII);
    }

    private byte[] binding() {
        return (host + "|" + port + "|" + username + "|" + fingerprint).getBytes(StandardCharsets.UTF_8);
    }

    private SecretKey tokenKey() throws Exception {
        if (keyStore.containsAlias(TOKEN_KEY)) return (SecretKey) keyStore.getKey(TOKEN_KEY, null);
        KeyGenerator generator = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore");
        generator.init(new KeyGenParameterSpec.Builder(TOKEN_KEY, KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT)
            .setBlockModes(KeyProperties.BLOCK_MODE_GCM).setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE).build());
        return generator.generateKey();
    }

    private static String encode(byte[] value) { return Base64.encodeToString(value, Base64.NO_WRAP); }
}
