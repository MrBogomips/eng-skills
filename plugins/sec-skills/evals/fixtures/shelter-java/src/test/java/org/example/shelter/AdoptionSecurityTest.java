package org.example.shelter;

import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.jwt;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.test.web.servlet.MockMvc;

@SpringBootTest
@AutoConfigureMockMvc
class AdoptionSecurityTest {
    @Autowired
    MockMvc mvc;

    @Test
    void volunteerCannotApprove() throws Exception {
        mvc.perform(post("/adoptions/1/approve").with(jwt().authorities(new SimpleGrantedAuthority("adoptions.request"))))
                .andExpect(status().isForbidden());
    }

    @Test
    void anyoneBrowsesTheAnimals() throws Exception {
        mvc.perform(get("/animals")).andExpect(status().isOk());
    }
}
