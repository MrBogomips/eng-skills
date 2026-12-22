import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import jakarta.persistence.EntityManagerFactory;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeSet;
import java.util.regex.Pattern;
import org.hibernate.engine.spi.SessionFactoryImplementor;
import org.hibernate.metamodel.CollectionClassification;
import org.hibernate.metamodel.mapping.AttributeMapping;
import org.hibernate.metamodel.mapping.EmbeddableValuedModelPart;
import org.hibernate.metamodel.mapping.EntityMappingType;
import org.hibernate.metamodel.mapping.ForeignKeyDescriptor;
import org.hibernate.metamodel.mapping.ModelPart;
import org.hibernate.metamodel.mapping.NonAggregatedIdentifierMapping;
import org.hibernate.metamodel.mapping.PluralAttributeMapping;
import org.hibernate.metamodel.mapping.SelectableMapping;
import org.hibernate.metamodel.mapping.internal.ToOneAttributeMapping;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;

/**
 * Compares the census of personal data with the model Hibernate maps: embedded types, collections, map keys, links,
 * audit tables and new entities included. To adapt: the package and the census path (the same as {@code census} in the
 * tailoring). With several persistence units, the names start with the name of the factory's bean.
 */
@SpringBootTest
class PersonalDataCensusTest {
    private static final String CENSUS = "docs/security/personal-data.md";
    private static final Pattern ENTRY = Pattern.compile("^\\s*- (?:\\{\\s*field:\\s*)?\"?([\\w.$]+)\"?\\s*(?:[,}#].*)?$",
            Pattern.MULTILINE | Pattern.UNICODE_CHARACTER_CLASS);

    @Autowired
    private Map<String, EntityManagerFactory> factories;

    @Test
    void everyStoredFieldIsListed() throws IOException {
        Set<String> stored = new TreeSet<>();
        factories.forEach((bean, factory) -> addEntities(stored, factories.size() > 1 ? bean + "." : "", factory));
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

    private static void addEntities(Set<String> out, String prefix, EntityManagerFactory factory) {
        List<EntityMappingType> entities = new ArrayList<>();
        factory.unwrap(SessionFactoryImplementor.class).getRuntimeMetamodels().getMappingMetamodel()
                .forEachEntityDescriptor(entities::add);
        Set<String> seen = new HashSet<>();
        Set<String> shared = new HashSet<>();
        entities.stream().map(e -> shortName(e.getEntityName())).filter(n -> !seen.add(n)).forEach(shared::add);
        for (EntityMappingType entity : entities) {
            // Two entities whose classes have the same name are told apart by their package.
            String name = shortName(entity.getEntityName());
            addEntity(out, entity, prefix + (shared.contains(name) ? entity.getEntityName() : name));
        }
    }

    private static String shortName(String entity) {
        return entity.substring(entity.lastIndexOf('.') + 1);
    }

    private static void addEntity(Set<String> out, EntityMappingType entity, String name) {
        EntityMappingType parent = entity.getSuperMappingType();
        if (parent == null) {
            if (entity.getIdentifierMapping() instanceof NonAggregatedIdentifierMapping several) {
                several.getVirtualIdEmbeddable().forEachAttributeMapping(a -> add(out, a, name + "." + a.getAttributeName()));
            } else {
                add(out, entity.getIdentifierMapping(), name + "." + entity.getIdentifierMapping().getAttributeName());
            }
        }
        entity.forEachAttributeMapping(attribute -> {
            boolean inherited = parent != null && parent.findAttributeMapping(attribute.getAttributeName()) != null;
            if (!inherited && !attribute.getAttributeName().equals("_identifierMapper")) {
                add(out, attribute, name + "." + attribute.getAttributeName());
            }
        });
    }

    private static void add(Set<String> out, ModelPart part, String field) {
        if (part instanceof PluralAttributeMapping many) {
            // The key of a map, unless it is a field of the value (@MapKey). The position in a list says nothing.
            CollectionClassification kind = many.getMappedType().getCollectionSemantics().getCollectionClassification();
            boolean position = kind == CollectionClassification.LIST || kind == CollectionClassification.ARRAY;
            if (many.getIndexDescriptor() != null && !position && many.getIndexMetadata().getIndexPropertyName() == null) {
                add(out, many.getIndexDescriptor(), field + ".$key");
            }
            if (!many.getCollectionDescriptor().isInverse()) {
                add(out, many.getElementDescriptor(), field);
            }
        } else if (part instanceof EmbeddableValuedModelPart embedded) {
            embedded.getEmbeddableTypeDescriptor()
                    .forEachAttributeMapping((AttributeMapping a) -> add(out, a, field + "." + a.getAttributeName()));
        } else if (!isCalculated(part) && !isOtherSide(part)) {
            out.add(field);
        }
    }

    private static boolean isCalculated(ModelPart part) {
        return part instanceof SelectableMapping column && column.isFormula();
    }

    /** The side of a relation that stores nothing, because the other one holds the link. */
    private static boolean isOtherSide(ModelPart part) {
        return part instanceof ToOneAttributeMapping one && one.getSideNature() == ForeignKeyDescriptor.Nature.TARGET;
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
