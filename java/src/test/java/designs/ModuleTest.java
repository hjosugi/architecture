package designs;

import org.junit.jupiter.api.Test;
import org.springframework.modulith.core.ApplicationModules;

class ModuleTest {
    @Test
    void modulesOnlyDependOnPublicInterfaces() {
        ApplicationModules.of(Application.class).verify();
    }
}
