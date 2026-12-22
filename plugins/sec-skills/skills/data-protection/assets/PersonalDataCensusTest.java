import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import jakarta.persistence.EntityManagerFactory;
import jakarta.persistence.metamodel.Attribute;
import jakarta.persistence.metamodel.EmbeddableType;
import jakarta.persistence.metamodel.ManagedType;
import jakarta.persistence.metamodel.PluralAttribute;
import jakarta.persistence.metamodel.SingularAttribute;
import jakarta.persistence.metamodel.Type;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import java.util.TreeSet;
import java.util.regex.Pattern;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;

/**
 * Compares the census of personal data with the JPA metamodel: embedded types, element collections and new entities
 * included. Adapt the package and how the test gets the factory; keep the class name and the "census:" messages, which
 * the check census-complete reads.
 */
@SpringBootTest
class PersonalDataCensusTest {
    private static final String CENSUS = "docs/security/personal-data.md";
    private static final Pattern ENTRY =
            Pattern.compile("^\\s*- (?:\\{\\s*field:\\s*)?\"?([\\w.$]+)\"?\\s*(?:[,}#].*)?$", Pattern.MULTILINE);

    @Autowired
    private EntityManagerFactory factory;

    @Test
    void everyStoredFieldIsListed() throws IOException {
        Set<String> stored = new TreeSet<>();
        factory.getMetamodel().getEntities().forEach(entity -> addFields(stored, entity, entity.getName()));
        Set<String> listed = listed();

        List<String> problems = new ArrayList<>();
        stored.stream().filter(f -> !listed.contains(f)).forEach(f -> problems.add("census: " + f + " is stored and not listed"));
        listed.stream().filter(f -> !stored.contains(f)).forEach(f -> problems.add("census: " + f + " is listed and not stored"));

        assertFalse(stored.isEmpty(), "census: the model is empty");
        assertTrue(problems.isEmpty(), "\n" + String.join("\n", problems));
    }

    private static void addFields(Set<String> out, ManagedType<?> type, String name) {
        for (Attribute<?, ?> attribute : type.getAttributes()) {
            Type<?> value = attribute instanceof PluralAttribute<?, ?, ?> many
                    ? many.getElementType() : ((SingularAttribute<?, ?>) attribute).getType();
            boolean otherSide = attribute instanceof PluralAttribute && attribute.isAssociation();
            if (value instanceof EmbeddableType<?> embedded) {
                addFields(out, embedded, name + "." + attribute.getName());
            } else if (!otherSide) {
                out.add(name + "." + attribute.getName());
            }
        }
    }

    private static Set<String> listed() throws IOException {
        Path folder = Path.of("").toAbsolutePath();
        while (folder != null && !Files.exists(folder.resolve(CENSUS))) {
            folder = folder.getParent();
        }
        assertTrue(folder != null, "census: " + CENSUS + " not found");
        String front = Files.readString(folder.resolve(CENSUS)).split("\\R---")[0];
        return new TreeSet<>(ENTRY.matcher(front).results().map(m -> m.group(1)).toList());
    }
}
