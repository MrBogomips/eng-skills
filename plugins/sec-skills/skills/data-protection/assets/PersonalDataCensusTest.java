import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import jakarta.persistence.EntityManagerFactory;
import jakarta.persistence.ManyToMany;
import jakarta.persistence.MapKey;
import jakarta.persistence.OneToMany;
import jakarta.persistence.OneToOne;
import jakarta.persistence.metamodel.Attribute;
import jakarta.persistence.metamodel.EmbeddableType;
import jakarta.persistence.metamodel.ManagedType;
import jakarta.persistence.metamodel.MapAttribute;
import jakarta.persistence.metamodel.PluralAttribute;
import jakarta.persistence.metamodel.SingularAttribute;
import jakarta.persistence.metamodel.Type;
import java.io.IOException;
import java.lang.annotation.Annotation;
import java.lang.reflect.AnnotatedElement;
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
 * Compares the census of personal data with the JPA metamodel: embedded types, collections, map keys, links and new
 * entities included. To adapt: the package, the census path (the same as {@code census} in the tailoring) and how the
 * test gets the factories.
 */
@SpringBootTest
class PersonalDataCensusTest {
    private static final String CENSUS = "docs/security/personal-data.md";
    private static final Pattern ENTRY =
            Pattern.compile("^\\s*- (?:\\{\\s*field:\\s*)?\"?([\\w.$]+)\"?\\s*(?:[,}#].*)?$", Pattern.MULTILINE);

    /** With more than one persistence unit, give each a prefix, such as "Billing.", used in the census too. */
    @Autowired
    private EntityManagerFactory factory;

    @Test
    void everyStoredFieldIsListed() throws IOException {
        Set<String> stored = new TreeSet<>();
        factory.getMetamodel().getEntities().forEach(entity -> addFields(stored, entity, entity.getName()));
        // The check census-complete names this file, to know what the test saw.
        String file = System.getenv("SEC_SKILLS_STORED_FIELDS");
        if (file != null && !file.isEmpty()) {
            Files.write(Path.of(file), stored);
        }

        Set<String> listed = listed();

        List<String> problems = new ArrayList<>();
        stored.stream().filter(f -> !listed.contains(f)).forEach(f -> problems.add("census: " + f + " is stored and not listed"));
        listed.stream().filter(f -> !stored.contains(f)).forEach(f -> problems.add("census: " + f + " is listed and not stored"));

        assertFalse(stored.isEmpty(), "census: the model is empty");
        assertTrue(problems.isEmpty(), "\n" + String.join("\n", problems));
    }

    private static void addFields(Set<String> out, ManagedType<?> type, String name) {
        for (Attribute<?, ?> attribute : type.getAttributes()) {
            String field = name + "." + attribute.getName();
            if (attribute instanceof MapAttribute<?, ?, ?> map && annotation(attribute, MapKey.class) == null) {
                add(out, map.getKeyType(), field + ".key");
            }
            if (!isOtherSide(attribute)) {
                add(out, attribute instanceof PluralAttribute<?, ?, ?> many
                        ? many.getElementType() : ((SingularAttribute<?, ?>) attribute).getType(), field);
            }
        }
    }

    private static void add(Set<String> out, Type<?> value, String field) {
        if (value instanceof EmbeddableType<?> embedded) {
            addFields(out, embedded, field);
        } else {
            out.add(field);
        }
    }

    /** The side of a relation that stores nothing, because the other one holds the link. */
    private static boolean isOtherSide(Attribute<?, ?> attribute) {
        OneToOne one = annotation(attribute, OneToOne.class);
        OneToMany many = annotation(attribute, OneToMany.class);
        ManyToMany both = annotation(attribute, ManyToMany.class);
        return one != null && !one.mappedBy().isEmpty() || many != null && !many.mappedBy().isEmpty()
                || both != null && !both.mappedBy().isEmpty();
    }

    private static <A extends Annotation> A annotation(Attribute<?, ?> attribute, Class<A> kind) {
        return attribute.getJavaMember() instanceof AnnotatedElement member ? member.getAnnotation(kind) : null;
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
