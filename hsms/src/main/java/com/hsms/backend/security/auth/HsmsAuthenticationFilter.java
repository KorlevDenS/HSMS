package com.hsms.backend.security.auth;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.http.HttpHeaders;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;

@Component
public class HsmsAuthenticationFilter extends OncePerRequestFilter {

    private final HsmsTokenService tokenService;

    private final com.hsms.backend.common.HsmsAccessService access;

    public HsmsAuthenticationFilter(HsmsTokenService tokenService, com.hsms.backend.common.HsmsAccessService access) {
        this.access = access;
        this.tokenService = tokenService;
    }

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain chain) throws ServletException, IOException {
        String token = bearerToken(request);
        if (token != null && SecurityContextHolder.getContext().getAuthentication() == null) {
            try {
                HsmsPrincipal principal = tokenService.parse(token);
                var user = access.requireUser(principal.id());
                if (!user.getLogin().equals(principal.login()) || !access.roles(user).equals(principal.roles())) {
                    throw new IllegalArgumentException("Права изменились. Войдите заново.");
                }
                UsernamePasswordAuthenticationToken authentication = new UsernamePasswordAuthenticationToken(
                        principal,
                        token,
                        principal.authorities()
                );
                SecurityContextHolder.getContext().setAuthentication(authentication);
            } catch (IllegalArgumentException | com.hsms.backend.common.HsmsException ignored) {
                SecurityContextHolder.clearContext();
            }
        }
        chain.doFilter(request, response);
    }

    private String bearerToken(HttpServletRequest request) {
        String header = request.getHeader(HttpHeaders.AUTHORIZATION);
        if (header == null || !header.startsWith("Bearer ")) {
            return null;
        }
        return header.substring("Bearer ".length()).trim();
    }
}
