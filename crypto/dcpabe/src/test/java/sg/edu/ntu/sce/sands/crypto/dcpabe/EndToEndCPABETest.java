package sg.edu.ntu.sce.sands.crypto.dcpabe;

import org.junit.jupiter.api.Test;
import sg.edu.ntu.sce.sands.crypto.dcpabe.ac.AccessStructure;
import sg.edu.ntu.sce.sands.crypto.dcpabe.key.PersonalKey;
import java.util.*;
import java.io.FileWriter;
import java.io.ByteArrayOutputStream;
import java.io.ObjectOutputStream;
import java.lang.reflect.Field;
import java.nio.charset.StandardCharsets;
import static org.junit.jupiter.api.Assertions.*;

public class EndToEndCPABETest {

    private static int getSerializedSize(Object obj) {
        if (obj == null) return 0;
        try {
            ByteArrayOutputStream baos = new ByteArrayOutputStream();
            ObjectOutputStream oos = new ObjectOutputStream(baos);
            oos.writeObject(obj);
            oos.close();
            return baos.size();
        } catch (Exception e) {
            return getCryptoSize(obj);
        }
    }

    private static int getCryptoSize(Object obj) {
        return getCryptoSize(obj, new HashSet<>());
    }

    private static int getCryptoSize(Object obj, Set<Object> visited) {
        if (obj == null) return 0;
        if (!visited.add(obj)) return 0;
        if (obj instanceof it.unisa.dia.gas.jpbc.Element) {
            return ((it.unisa.dia.gas.jpbc.Element) obj).toBytes().length;
        }
        if (obj instanceof String) {
            return ((String) obj).getBytes(StandardCharsets.UTF_8).length;
        }
        if (obj instanceof byte[]) {
            return ((byte[]) obj).length;
        }
        if (obj instanceof Map) {
            int size = 0;
            for (Map.Entry<?, ?> entry : ((Map<?, ?>) obj).entrySet()) {
                size += getCryptoSize(entry.getKey(), visited);
                size += getCryptoSize(entry.getValue(), visited);
            }
            return size;
        }
        if (obj instanceof Collection) {
            int size = 0;
            for (Object item : (Collection) obj) {
                size += getCryptoSize(item, visited);
            }
            return size;
        }
        if (obj.getClass().isArray()) {
            int size = 0;
            int len = java.lang.reflect.Array.getLength(obj);
            for (int i = 0; i < len; i++) {
                size += getCryptoSize(java.lang.reflect.Array.get(obj, i), visited);
            }
            return size;
        }
        String className = obj.getClass().getName();
        if (className.startsWith("java.") || className.startsWith("javax.") || 
            className.startsWith("sun.") || className.startsWith("it.unisa.dia.gas.plaf.jpbc")) {
            return 0;
        }
        int size = 0;
        Class<?> clazz = obj.getClass();
        while (clazz != null && clazz != Object.class) {
            for (Field f : clazz.getDeclaredFields()) {
                if (java.lang.reflect.Modifier.isStatic(f.getModifiers())) continue;
                if (f.isSynthetic()) continue;
                f.setAccessible(true);
                try {
                    size += getCryptoSize(f.get(obj), visited);
                } catch (Exception e) { /* ignore */ }
            }
            clazz = clazz.getSuperclass();
        }
        return size;
    }

    public static void runCustomTest(
            String authorityId, List<String> authorityAttrs,
            String userId, List<String> userAttrs,
            String policyExpr, String semanticPayload) {
        GlobalParameters gp = DCPABE.globalSetup(160);
        AuthorityKeys auth = DCPABE.authoritySetup(authorityId, gp, authorityAttrs.toArray(new String[0]));
        PublicKeys publicKeys = new PublicKeys();
        publicKeys.subscribeAuthority(auth.getPublicKeys());
        PersonalKeys userKeys = new PersonalKeys(userId);
        for (String attr : userAttrs) {
            Object keyObj = DCPABE.keyGen(userId, attr, auth.getSecretKeys().get(attr), gp);
            if (keyObj instanceof PersonalKey) userKeys.addKey((PersonalKey) keyObj);
        }
        AccessStructure policy = AccessStructure.buildFromPolicy(policyExpr);
        Message message = DCPABE.generateRandomMessage(gp);
        Ciphertext ct = DCPABE.encrypt(message, policy, gp, publicKeys);
        Message decrypted = DCPABE.decrypt(ct, userKeys, gp);
        boolean exactMatch = Arrays.equals(message.getM(), decrypted.getM());
        assertTrue(exactMatch, "Decrypt must match original for policy: " + policyExpr);
    }

    @Test
    public void testCustomRegulatoryVC() {
        runCustomTest(
            "RegulatoryAgency", Arrays.asList("RoleVerifier", "AgeGE18", "DeptCS"),
            "Alice", Arrays.asList("RoleVerifier", "AgeGE18", "DeptCS"),
            "and RoleVerifier or AgeGE18 DeptCS",
            "VC:iss=Regulator|sub=Alice|age=25|role=Verifier|hash=0xabc123"
        );
        
        try {
            System.out.println("\n🚀 [Auto-Trigger] Generating Paper Evaluation JSON (Dual-Engine)...");
            runBenchmarkAndExportJSON();
        } catch (Exception e) {
            System.err.println("❌ JSON Generation Failed: " + e.getMessage());
            e.printStackTrace();
        }
    }

    public void runBenchmarkAndExportJSON() throws Exception {
        int[] attrCounts = {1,3,5,10,20,50,100};
        long t0 = System.nanoTime();
        GlobalParameters gp = DCPABE.globalSetup(160);
        double setupTime = (System.nanoTime() - t0) / 1_000_000.0;
        int gpSizeBytes = getSerializedSize(gp);
        
        StringBuilder json = new StringBuilder();
        json.append("[\n");
        
        for (int i = 0; i < attrCounts.length; i++) {
            int n = attrCounts[i];
            System.out.println("🔹 Testing N=" + n + " attributes...");
            String[] attrs = new String[n];
            for (int j = 0; j < n; j++) attrs[j] = "attr" + j;
            
            String policyStr = buildAndPolicyForBench(attrs);
            AccessStructure policy = AccessStructure.buildFromPolicy(policyStr);
            
            t0 = System.nanoTime();
            AuthorityKeys auth = DCPABE.authoritySetup("AuthBench", gp, attrs);
            double authSetupTime = (System.nanoTime() - t0) / 1_000_000.0;
            
            PublicKeys pk = new PublicKeys();
            pk.subscribeAuthority(auth.getPublicKeys());
            int pkSizeBytes = getSerializedSize(pk);
            
            t0 = System.nanoTime();
            PersonalKeys userKeys = new PersonalKeys("UserBench");
            for (String attr : attrs) {
                Object keyObj = DCPABE.keyGen("UserBench", attr, auth.getSecretKeys().get(attr), gp);
                if (keyObj instanceof PersonalKey) userKeys.addKey((PersonalKey) keyObj);
            }
            double keygenTime = (System.nanoTime() - t0) / 1_000_000.0;
            int skSizeBytes = getSerializedSize(userKeys);
            
            Message msg = DCPABE.generateRandomMessage(gp);
            t0 = System.nanoTime();
            Ciphertext ct = DCPABE.encrypt(msg, policy, gp, pk);
            double encTime = (System.nanoTime() - t0) / 1_000_000.0;
            int ctSizeBytes = getSerializedSize(ct);
            
            t0 = System.nanoTime();
            Message dec = DCPABE.decrypt(ct, userKeys, gp);
            double decTime = (System.nanoTime() - t0) / 1_000_000.0;
            
            json.append(String.format(
                "  {\"n\": %d, \"setup_ms\": %.2f, \"auth_ms\": %.2f, \"keygen_ms\": %.2f, \"enc_ms\": %.2f, \"dec_ms\": %.2f, \"gp_bytes\": %d, \"pk_bytes\": %d, \"sk_bytes\": %d, \"ct_bytes\": %d}%s\n",
                n, setupTime, authSetupTime, keygenTime, encTime, decTime, gpSizeBytes, pkSizeBytes, skSizeBytes, ctSizeBytes, 
                (i == attrCounts.length - 1 ? "" : ",")
            ));
        }
        json.append("]");
        
        String outputPath = "/home/jia/regpriv-ssi/dcpabe_benchmark_results.json";
        try (FileWriter fw = new FileWriter(outputPath)) {
            fw.write(json.toString());
        }
        System.out.println("✅ Benchmark complete. JSON saved to: " + outputPath);
    }

    private String buildAndPolicyForBench(String[] attrs) {
        if (attrs.length == 1) return attrs[0];
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < attrs.length - 1; i++) {
            sb.append("and ").append(attrs[i]).append(" ");
        }
        sb.append(attrs[attrs.length - 1]);
        return sb.toString();
    }
}
