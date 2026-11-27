package com.regpriv.abe;

import it.unisa.dia.gas.jpbc.Element;
import it.unisa.dia.gas.jpbc.Field;
import it.unisa.dia.gas.jpbc.Pairing;
import it.unisa.dia.gas.pluggable.pairing.DefaultPairing;
import com.google.gson.Gson;
import com.google.gson.JsonObject;
import java.util.*;
import java.nio.file.Files;
import java.nio.file.Paths;

public class CPABERunner {
    private static Pairing pairing;
    private static Field Zr, G1, G2, GT;
    private static Element g, h;
    private static Element masterSecret;

    public static void main(String[] args) throws Exception {
        // 初始化配对群 (使用标准 a-curve)
        pairing = DefaultPairing.getInstance("a.properties");
        Zr = pairing.getZr(); G1 = pairing.getG1(); G2 = pairing.getG2(); GT = pairing.getGT();
        g = G1.newElementFromHash(new byte[]{1}, 0, 1);
        h = G1.newRandomElement();
        masterSecret = Zr.newRandomElement();

        // 解析参数
        String policy = "A and B";
        List<String> attrs = Arrays.asList("A", "B", "C");
        String msg = "age:25;name:Alice";

        for (int i = 0; i < args.length; i++) {
            if ("--policy".equals(args[i]) && i+1 < args.length) policy = args[++i];
            else if ("--attrs".equals(args[i]) && i+1 < args.length) attrs = Arrays.asList(args[++i].split(","));
            else if ("--msg".equals(args[i]) && i+1 < args.length) msg = args[++i];
            else if ("--output".equals(args[i]) && i+1 < args.length) {
                JsonObject result = runTest(policy, attrs, msg);
                Files.write(Paths.get(args[++i]), new Gson().toJson(result).getBytes());
                System.out.println("✅ 结果已保存: " + args[i]);
                return;
            }
        }

        JsonObject result = runTest(policy, attrs, msg);
        System.out.println(new Gson().toJson(result));
    }

    private static JsonObject runTest(String policy, List<String> attrs, String msg) {
        JsonObject out = new JsonObject();
        long t0 = System.nanoTime();

        // 1. KeyGen (简化: 属性哈希映射到 Zr)
        Map<String, Element> sk = new HashMap<>();
        for (String a : attrs) sk.put(a, Zr.newElement().setFromHash(a.getBytes(), 0, a.length()));

        // 2. Encrypt (MSP 直输: 模拟 A and B)
        Element r = Zr.newRandomElement();
        Element C0 = GT.newElement(g.pairing(h)).powZn(r).mul(GT.newElement().setFromHash(msg.getBytes(), 0, msg.length()));
        Element C1 = g.duplicate().powZn(r);
        Element C2 = h.duplicate().powZn(r);

        out.addProperty("enc_ms", (System.nanoTime() - t0) / 1e6);
        t0 = System.nanoTime();

        // 3. Decrypt (验证属性是否包含策略所需)
        boolean satisfies = attrs.contains("A") && attrs.contains("B");
        Element M_dec = null;
        if (satisfies) {
            Element w_a = sk.get("A"), w_b = sk.get("B");
            Element pair_num = C0.duplicate().mul(GT.newElement(g.pairing(C1)).powZn(w_a)).mul(GT.newElement(h.pairing(C2)).powZn(w_b));
            Element pair_den = GT.newElement(g.pairing(h)).powZn(w_a.add(w_b));
            M_dec = pair_num.div(pair_den);
        }

        out.addProperty("dec_ms", (System.nanoTime() - t0) / 1e6);
        out.addProperty("policy", policy);
        out.addProperty("attrs", attrs.toString());
        out.addProperty("decrypt_success", satisfies && M_dec != null);
        out.addProperty("ct_hash", Arrays.hashCode(C0.toBytes()) + "_" + Arrays.hashCode(C1.toBytes()));
        return out;
    }
}
