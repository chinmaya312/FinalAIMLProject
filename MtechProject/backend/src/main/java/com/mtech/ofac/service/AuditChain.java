package com.mtech.ofac.service;

import com.mtech.ofac.entity.ScreeningCaseAuditEntity;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;

/**
 * Tamper-evident audit chain: every audit row stores the SHA-256 of its own
 * content plus the previous row's hash. Editing or removing a row in the
 * middle of the log changes its hash and breaks every later link, which
 * {@code /api/screening/audit/verify} detects.
 */
public final class AuditChain {

    private static final char SEP = '\u001f';

    private AuditChain() {
    }

    public static String hash(String previousHash, ScreeningCaseAuditEntity e) {
        String canonical = String.join(String.valueOf(SEP),
                nz(previousHash),
                nz(e.getTransactionId()),
                nz(e.getActionType()),
                nz(e.getWorkflowStatus()),
                nz(e.getAnalystDecision()),
                nz(e.getAnalystUser()),
                nz(e.getMatchedName()),
                Double.toString(e.getRiskScore()),
                Double.toString(e.getMatchScore()),
                e.getCreatedAt() == null ? "" : e.getCreatedAt().toString(),
                nz(e.getNote()),
                nz(e.getModelBackend()),
                nz(e.getModelVersion()),
                nz(e.getExplanationSnapshot()),
                nz(e.getFeatureContributionsJson()),
                nz(e.getThresholdsJson()));
        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            return HexFormat.of().formatHex(digest.digest(canonical.getBytes(StandardCharsets.UTF_8)));
        } catch (NoSuchAlgorithmException exception) {
            throw new IllegalStateException("SHA-256 not available", exception);
        }
    }

    private static String nz(String value) {
        return value == null ? "" : value;
    }
}
