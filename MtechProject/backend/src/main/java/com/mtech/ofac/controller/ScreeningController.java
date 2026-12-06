package com.mtech.ofac.controller;

import com.mtech.ofac.model.AnalystDecisionRequest;
import com.mtech.ofac.model.AuditVerification;
import com.mtech.ofac.model.PaymentScreeningRequest;
import com.mtech.ofac.model.ScreeningCase;
import com.mtech.ofac.model.ScreeningCaseAudit;
import com.mtech.ofac.model.ScreeningResponse;
import com.mtech.ofac.service.ScreeningCaseService;
import com.mtech.ofac.service.ScreeningService;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;

@RestController
@RequestMapping("/api/screening")
public class ScreeningController {

    private final ScreeningService screeningService;
    private final ScreeningCaseService screeningCaseService;

    public ScreeningController(ScreeningService screeningService,
                               ScreeningCaseService screeningCaseService) {
        this.screeningService = screeningService;
        this.screeningCaseService = screeningCaseService;
    }

    @PostMapping
    public ScreeningResponse screenPayment(@Valid @RequestBody PaymentScreeningRequest request) {
        ScreeningResponse response = screeningService.screenPayment(request);
        screeningCaseService.recordScreening(response);
        return response;
    }

    @GetMapping("/cases")
    public List<ScreeningCase> getCases(@RequestParam(required = false) String workflowStatus) {
        return screeningCaseService.listCases(workflowStatus);
    }

    @GetMapping("/audit/verify")
    public AuditVerification verifyAuditChain() {
        return screeningCaseService.verifyAuditChain();
    }

    @GetMapping("/cases/{transactionId}/audit")
    public List<ScreeningCaseAudit> getCaseAudit(@PathVariable String transactionId) {
        return screeningCaseService.getAuditTrail(transactionId);
    }

    @PostMapping("/cases/{transactionId}/decision")
    public ScreeningCase submitDecision(@PathVariable String transactionId,
                                        @Valid @RequestBody AnalystDecisionRequest request) {
        ScreeningCase updated = screeningCaseService.applyDecision(
                transactionId,
                request.decision(),
            request.analystUser(),
                request.comment()
        );

        if (updated == null) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "Transaction not found");
        }

        return updated;
    }
}
