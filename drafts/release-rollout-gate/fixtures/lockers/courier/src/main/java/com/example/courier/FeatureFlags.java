package com.example.courier;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ThreadLocalRandom;
import org.yaml.snakeyaml.Yaml;

public class FeatureFlags {

    private final Map<String, Map<String, Object>> flags = new HashMap<>();

    static FeatureFlags read(Path file) throws IOException {
        FeatureFlags result = new FeatureFlags();
        Map<String, List<Map<String, Object>>> content = new Yaml().load(Files.readString(file));
        content.get("flags").forEach(flag -> result.flags.put((String) flag.get("name"), flag));
        return result;
    }

    boolean isOn(String name) {
        Map<String, Object> flag = flags.getOrDefault(name, Map.of("on", true));
        if (flag.get("percent") instanceof Integer percent) {
            return ThreadLocalRandom.current().nextInt(100) < percent;
        }
        return Boolean.TRUE.equals(flag.get("on"));
    }
}
