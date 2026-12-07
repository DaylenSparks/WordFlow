package com.wordflow.app;

import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;
import com.jcraft.jsch.Identity;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.KeyPairGenerator;
import java.security.KeyStore;
import java.security.PrivateKey;
import java.security.Signature;
import java.security.interfaces.RSAPublicKey;

/** OpenSSH public-key authentication with a non-exportable device signing key. */
final class DeviceSshIdentity implements Identity {
    private static final String ALIAS = "wordflow.sync.ssh.rsa";
    private final PrivateKey signingKey;
    private final byte[] publicBlob;

    DeviceSshIdentity(KeyStore store) throws GeneralSecurityException {
        if (!store.containsAlias(ALIAS)) {
            KeyPairGenerator generator = KeyPairGenerator.getInstance(KeyProperties.KEY_ALGORITHM_RSA, "AndroidKeyStore");
            generator.initialize(new KeyGenParameterSpec.Builder(ALIAS, KeyProperties.PURPOSE_SIGN)
                .setKeySize(2048)
                .setDigests(KeyProperties.DIGEST_SHA256, KeyProperties.DIGEST_SHA512)
                .setSignaturePaddings(KeyProperties.SIGNATURE_PADDING_RSA_PKCS1)
                .build());
            generator.generateKeyPair();
        }
        signingKey = (PrivateKey) store.getKey(ALIAS, null);
        RSAPublicKey key = (RSAPublicKey) store.getCertificate(ALIAS).getPublicKey();
        publicBlob = sshStrings(ascii("ssh-rsa"), key.getPublicExponent().toByteArray(), key.getModulus().toByteArray());
    }

    String authorizedKey() {
        return "ssh-rsa " + Base64.encodeToString(publicBlob, Base64.NO_WRAP) + " WordFlow-Android";
    }

    private static byte[] ascii(String value) {
        return value.getBytes(StandardCharsets.US_ASCII);
    }

    private static byte[] sshStrings(byte[]... fields) {
        int size = 0;
        for (byte[] field : fields) size += 4 + field.length;
        ByteBuffer packet = ByteBuffer.allocate(size);
        for (byte[] field : fields) packet.putInt(field.length).put(field);
        return packet.array();
    }

    @Override public byte[] getSignature(byte[] data, String algorithm) {
        String digest;
        if ("rsa-sha2-256".equals(algorithm)) digest = "SHA256withRSA";
        else if ("rsa-sha2-512".equals(algorithm)) digest = "SHA512withRSA";
        else return null;
        try {
            Signature signer = Signature.getInstance(digest);
            signer.initSign(signingKey);
            signer.update(data);
            return sshStrings(ascii(algorithm), signer.sign());
        } catch (GeneralSecurityException e) {
            throw new IllegalStateException("设备密钥签名失败。", e);
        }
    }

    @Override public byte[] getSignature(byte[] data) { return getSignature(data, "rsa-sha2-256"); }
    @Override public byte[] getPublicKeyBlob() { return publicBlob.clone(); }
    @Override public String getAlgName() { return "ssh-rsa"; }
    @Override public String getName() { return ALIAS; }
    @Override public boolean isEncrypted() { return false; }
    @Override public boolean setPassphrase(byte[] passphrase) { return true; }
    @Override public void clear() { /* The private key remains inside Android Keystore. */ }
}
