package com.hsms.backend.auth.service;

import com.hsms.backend.ServiceFixture;
import com.hsms.backend.auth.model.Role;
import com.hsms.backend.auth.repository.*;
import com.hsms.backend.common.*;
import com.hsms.backend.harvester.api.HarvesterApi;
import com.hsms.backend.security.auth.HsmsTokenService;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.EnumSource;
import org.springframework.security.crypto.password.PasswordEncoder;
import java.util.*;

import static org.mockito.Mockito.*;
import static org.assertj.core.api.Assertions.*;

class AuthUnitTests extends ServiceFixture {
    private final RoleRepository roles = mock();
    private final HsmsUserRepository users = mock();
    private final PasswordEncoder passwords = mock();
    private final HsmsTokenService tokens = mock();
    private final HarvesterApi harvesters = mock();
    private final AuthService service = new AuthService(roles,users,access,audit,dto,harvesters,passwords,tokens);

    @Test
    void login() {
        actor.setPassword("stored");
        when(users.findByLogin("tester")).thenReturn(Optional.of(actor));
        when(passwords.matches("input","stored")).thenReturn(true);
        when(tokens.issue(any())).thenReturn("session");
        assertThat(service.login(new LoginRequest("tester","input")).token()).isEqualTo("session");
        verify(users,never()).save(any());
    }

    @Test
    void denied() {
        when(users.findByLogin("tester")).thenReturn(Optional.of(actor));
        assertThatThrownBy(() -> service.login(new LoginRequest("tester","bad"))).isInstanceOf(HsmsException.class);
        verifyNoInteractions(tokens);
    }

    @Test
    void create() {
        var role = new Role();
        role.setName("ROLE_HARVESTER_CREW");
        when(roles.findByName(role.getName())).thenReturn(Optional.of(role));
        when(passwords.encode("raw")).thenReturn("encoded");
        when(users.save(any())).thenAnswer(call -> {
            com.hsms.backend.auth.model.HsmsUser user = call.getArgument(0);
            user.setId(8L);
            return user;
        });
        service.createUser("tester",new UserCreateRequest("new","raw","New",null,null,Set.of(RoleCode.ROLE_HARVESTER_CREW)));
        verify(users).save(argThat(u -> "encoded".equals(u.getPassword()) && u.getRoles().contains(role)));
    }

    @ParameterizedTest
    @EnumSource(RoleCode.class)
    void bootstrap(RoleCode role) {
        when(access.roles(actor)).thenReturn(Set.of(role));
        when(dto.missions()).thenReturn(List.of(view));
        when(users.findAll()).thenReturn(List.of(actor));
        when(access.dto(actor)).thenReturn(mock(HsmsUserDto.class));
        var data = service.bootstrap("tester");
        assertThat(data.users()).hasSize(role == RoleCode.ROLE_ADMINISTRATOR ? 1 : 0);
        assertThat(data.missions()).hasSize(role == RoleCode.ROLE_HARVESTER_CREW ? 0 : 1);
        verify(dto,times(role == RoleCode.ROLE_ADMINISTRATOR ? 1 : 0)).auditSnapshot();
        verifyNoInteractions(audit);
    }
}
