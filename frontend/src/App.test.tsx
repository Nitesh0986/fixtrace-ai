import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AuthProvider } from "./contexts/AuthContext";
import { ToastProvider } from "./contexts/ToastContext";
import { AppRoutes } from "./App";
import { api } from "./services/api";

vi.mock("recharts", () => ({
  ResponsiveContainer: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
  PieChart: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
  Pie: () => <div />,
  Cell: () => <div />,
  AreaChart: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
  Area: () => <div />,
  BarChart: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
  Bar: () => <div />,
  XAxis: () => <div />,
  YAxis: () => <div />,
  CartesianGrid: () => <div />,
  Tooltip: () => <div />,
  Legend: () => <div />,
}));

vi.mock("react-leaflet", () => ({
  MapContainer: ({ children }: { children: React.ReactNode }) => <div data-testid="leaflet-map">{children}</div>,
  TileLayer: () => <div />,
  CircleMarker: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
  Circle: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
  Popup: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
}));

function renderRoute(initialRoute: string) {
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

describe("FIXTRACE Frontend Modules", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it("renders landing page with interactive lifecycle stages", async () => {
    renderRoute("/");
    expect(
      await screen.findByText(/Road Safety Doesn't End When Repairs Begin/i, {}, { timeout: 5000 })
    ).toBeInTheDocument();

    const stage3Btn = screen.getByText(/AI Visual Verification/i);
    await userEvent.click(stage3Btn);
    expect(screen.getByText(/STAGE 3: VERIFY/i)).toBeInTheDocument();
  });

  it("renders dashboard with backend telemetry and handles API failure gracefully", async () => {
    const getSpy = vi.spyOn(api, "get").mockImplementation(async (url: string) => {
      if (url === "/api/analytics/dashboard") {
        return {
          data: {
            kpis: {
              total_interventions: 12,
              completed_interventions: 4,
              visually_verified: 4,
              pending_verification: 4,
              failed_or_uncertain: 4,
              maintenance_alerts: 4,
              overdue_inspections: 4,
            },
            contains_demo_data: true,
            demo_record_count: 12,
            status_distribution: [{ name: "implemented", value: 4 }],
            verification_distribution: [{ name: "verified_visually", value: 4 }],
            type_distribution: [{ name: "speed_limit_sign", value: 2 }],
            condition_trends: [],
            recent_inspections: [],
            critical_alerts: [],
            geographic_distribution: [],
          },
        };
      }
      return { data: [] };
    });

    renderRoute("/app/dashboard");
    await waitFor(() => {
      expect(screen.getByText("Intelligence Overview")).toBeInTheDocument();
      expect(screen.getByText("12")).toBeInTheDocument();
    });
    expect(getSpy).toHaveBeenCalledWith("/api/analytics/dashboard");
  });

  it("renders error banner with retry when dashboard backend request fails", async () => {
    vi.spyOn(api, "get").mockRejectedValue(new Error("Network error"));
    renderRoute("/app/dashboard");
    await waitFor(() => {
      expect(
        screen.getByText(/Unable to load dashboard analytics from the backend API/i)
      ).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /Retry/i })).toBeInTheDocument();
    });
  });

  it("renders login form cleanly in production mode without exposing demo credentials", async () => {
    vi.spyOn(api, "get").mockImplementation(async (url: string) => {
      if (url === "/api/health") {
        return { data: { status: "healthy", demo_mode: false, needs_bootstrap: true } };
      }
      return { data: [] };
    });

    renderRoute("/login");
    expect(await screen.findByText(/Authority & Inspector Sign In/i, {}, { timeout: 5000 })).toBeInTheDocument();
    expect(screen.getByText(/Production Security Mode/i)).toBeInTheDocument();
    expect(screen.queryByText(/Hackathon Demo Credentials/i)).not.toBeInTheDocument();
    const emailInput = screen.getByLabelText(/Email Address/i) as HTMLInputElement;
    expect(emailInput.value).toBe("");
  });

  it("renders empty database production onboarding state on dashboard when zero interventions exist", async () => {
    vi.spyOn(api, "get").mockImplementation(async (url: string) => {
      if (url.startsWith("/api/analytics/dashboard")) {
        return {
          data: {
            kpis: {
              registered_locations: 0,
              total_interventions: 0,
              completed_interventions: 0,
              visually_verified: 0,
              pending_verification: 0,
              maintenance_alerts: 0,
              overdue_inspections: 0,
            },
            contains_demo_data: false,
            demo_record_count: 0,
            status_distribution: [],
            verification_distribution: [],
            type_distribution: [],
            condition_trends: [],
            recent_inspections: [],
            critical_alerts: [],
            geographic_distribution: [],
          },
        };
      }
      return { data: [] };
    });

    renderRoute("/app/dashboard");
    await waitFor(() => {
      expect(screen.getByText(/Production Database Initialized — Zero Records Logged Yet/i)).toBeInTheDocument();
      expect(screen.getByText(/Register First Road Intervention/i)).toBeInTheDocument();
    });
  });

  it("hides mutation controls for read-only evaluator role", async () => {
    localStorage.setItem("fixtrace_token", "eval-token");
    localStorage.setItem(
      "fixtrace_user",
      JSON.stringify({
        id: 5,
        email: "evaluator@fixtrace.gov.in",
        full_name: "Evaluator",
        role: "evaluator",
        is_active: true,
        created_at: "2026-01-01T00:00:00Z",
      })
    );
    vi.spyOn(api, "get").mockImplementation(async (url: string) => {
      if (url === "/api/auth/me") {
        return {
          data: {
            id: 5,
            email: "evaluator@fixtrace.gov.in",
            full_name: "Evaluator",
            role: "evaluator",
            is_active: true,
            created_at: "2026-01-01T00:00:00Z",
          },
        };
      }
      return { data: [] };
    });

    renderRoute("/app/interventions");
    await screen.findByText("Intervention Registry", {}, { timeout: 5000 });
    expect(screen.queryByRole("button", { name: /Register Intervention/i })).not.toBeInTheDocument();
  });

  it("renders Pilot Operations Dashboard with backend KPIs and DEMO DATA marker", async () => {
    vi.spyOn(api, "get").mockImplementation(async (url: string) => {
      if (url === "/api/analytics/pilot") {
        return {
          data: {
            pilot_theme: "Safer Speeds on Rural Roads and Highways",
            contains_demo_data: true,
            demo_record_count: 12,
            kpis: {
              monitored_locations: 12,
              registered_interventions: 12,
              verified_implementations: 4,
              open_maintenance_alerts: 4,
              inspection_completion_rate_pct: 66.7,
              evidence_review_backlog: 2,
              available_speed_observations: 6,
              measured_speed_observations: 0,
            },
            speed_observation_provenance: [{ source: "demo", count: 6 }],
            data_quality_indicators: [
              { metric: "Before & After Photo Pairs", value: 9, total: 12, pct: 75.0 },
            ],
            evidence_integrity: {
              total_evidence_files: 20,
              flagged_low_quality_images: 1,
              exif_gps_present_count: 0,
              gps_policy: "EXIF GPS is client-supplied and never treated as tamper-proof.",
            },
            deteriorated_or_flagged_sites: [],
          },
        };
      }
      return { data: [] };
    });

    renderRoute("/app/pilot");
    await waitFor(() => {
      expect(screen.getByText(/Pilot Operations & Evidence Quality Dashboard/i)).toBeInTheDocument();
      expect(screen.getByText("66.7%")).toBeInTheDocument();
      expect(screen.getByText(/Before & After Photo Pairs/i)).toBeInTheDocument();
    });
  });

  it("renders Copilot sign-in gate when unauthenticated and grounded workspace when signed in", async () => {
    renderRoute("/app/copilot");
    expect(await screen.findByText(/Role-Aware AI Decision Copilot/i, {}, { timeout: 5000 })).toBeInTheDocument();

    localStorage.setItem("fixtrace_token", "auth-token");
    localStorage.setItem(
      "fixtrace_user",
      JSON.stringify({
        id: 2,
        email: "authority@fixtrace.gov.in",
        full_name: "Authority Officer",
        role: "authority",
        is_active: true,
        created_at: "2026-01-01T00:00:00Z",
      })
    );
    vi.spyOn(api, "get").mockImplementation(async (url: string) => {
      if (url === "/api/auth/me") {
        return {
          data: {
            id: 2,
            email: "authority@fixtrace.gov.in",
            full_name: "Authority Officer",
            role: "authority",
            is_active: true,
            created_at: "2026-01-01T00:00:00Z",
          },
        };
      }
      if (url === "/api/copilot/priorities") {
        return {
          data: {
            role: "authority",
            role_scope: "Authority oversight scope",
            priorities: [
              {
                intervention_id: 1,
                code: "INT-001",
                title: "Speed Sign Repair",
                location_name: "NH-44",
                priority_score: 82,
                priority_tier: "Immediate Priority",
                reasons: ["Open alert"],
                recommended_next_inspection: "Within 48 hours",
                suggested_maintenance_action: "Replace sign",
                disclaimer: "Heuristic only.",
              },
            ],
          },
        };
      }
      return { data: [] };
    });

    renderRoute("/app/copilot");
    await waitFor(() => {
      expect(screen.getByText(/FIXTRACE AI Decision Copilot/i)).toBeInTheDocument();
      expect(screen.getByText(/Speed Sign Repair/i)).toBeInTheDocument();
    });
  });
});
