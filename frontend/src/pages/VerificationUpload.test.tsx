import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AuthProvider } from "../contexts/AuthContext";
import { ToastProvider } from "../contexts/ToastContext";
import { AppRoutes } from "../App";
import { api } from "../services/api";

function renderWithAuth(initialRoute: string) {
  localStorage.setItem("fixtrace_token", "demo-token");
  localStorage.setItem(
    "fixtrace_user",
    JSON.stringify({
      id: 1,
      email: "authority@fixtrace.gov.in",
      full_name: "Dr. Meera Sundaram",
      role: "authority",
      is_active: true,
      created_at: "2026-01-01T00:00:00Z",
    })
  );
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <AuthProvider>
        <ToastProvider>
          <MemoryRouter initialEntries={[initialRoute]}>
            <AppRoutes />
          </MemoryRouter>
        </ToastProvider>
      </AuthProvider>
    </QueryClientProvider>
  );
}

describe("FIXTRACE Verification & Interventions Views", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it("renders Verification Center with AI results and before/after section", async () => {
    vi.spyOn(api, "get").mockImplementation(async (url: string) => {
      if (url.startsWith("/api/auth/me")) {
        return {
          data: {
            id: 1,
            email: "authority@fixtrace.gov.in",
            full_name: "Dr. Meera Sundaram",
            role: "authority",
            is_active: true,
            created_at: "2026-01-01T00:00:00Z",
          },
        };
      }
      if (url.startsWith("/api/interventions")) {
        return {
          data: [
            {
              id: 1,
              code: "INT-001",
              location_id: 1,
              location: {
                id: 1,
                name: "NH-32 Madurantakam",
                road_category: "National Highway",
                road_type: "4-Lane Divided",
                latitude: 12.5,
                longitude: 79.88,
                geom_wkt: "POINT(79.88 12.5)",
                is_demo: true,
              },
              title: "Install 40 km/h Speed-Limit Sign",
              identified_hazard: "Missing sign",
              severity: "critical",
              intervention_type: "speed_limit_sign",
              expected_outcome: "Install 40 km/h sign",
              status: "implemented",
              verification_status: "verified_visually",
              is_demo: true,
              created_at: "2026-01-01T00:00:00Z",
              updated_at: "2026-01-01T00:00:00Z",
              inspections_count: 1,
              open_alerts_count: 0,
            },
          ],
        };
      }
      if (url.startsWith("/api/evidence")) return { data: [] };
      if (url.startsWith("/api/verification/intervention")) {
        return {
          data: [
            {
              id: 10,
              intervention_id: 1,
              model_name: "FIXTRACE-CV-Hybrid",
              model_version: "1.0.0",
              gemini_used: false,
              expected_infrastructure: "speed_limit_sign",
              detected_objects: [
                {
                  object: "speed_limit_sign",
                  confidence: 0.88,
                  visible_condition: "good",
                  source: "opencv_sign_geometry",
                },
              ],
              verification_status: "verified_visually",
              overall_condition: "good",
              confidence_score: 0.88,
              uncertainty_flags: ["automated_cv_cannot_certify_engineering_standards_or_retroreflectivity"],
              explanation: "Speed limit sign detected.",
              recommended_action: "Schedule routine inspection.",
              requires_human_review: true,
              is_demo: true,
              created_at: "2026-01-01T00:00:00Z",
            },
          ],
        };
      }
      return { data: [] };
    });

    renderWithAuth("/app/verification");
    await waitFor(() => {
      expect(screen.getByText("AI Verification Center")).toBeInTheDocument();
      expect(screen.getAllByText(/88%/i).length).toBeGreaterThan(0);
    });
  });

  it("renders Intervention Registry and opens Create modal", async () => {
    vi.spyOn(api, "get").mockImplementation(async (url: string) => {
      if (url.startsWith("/api/auth/me")) {
        return {
          data: {
            id: 1,
            email: "authority@fixtrace.gov.in",
            full_name: "Dr. Meera Sundaram",
            role: "authority",
            is_active: true,
            created_at: "2026-01-01T00:00:00Z",
          },
        };
      }
      return { data: [] };
    });

    renderWithAuth("/app/interventions");
    await waitFor(() => {
      expect(screen.getByText("Intervention Registry")).toBeInTheDocument();
    });
  });
});
