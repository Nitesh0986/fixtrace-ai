export type UserRole = "admin" | "authority" | "inspector" | "maintenance" | "evaluator";

export interface Authority {
  id: number;
  name: string;
  code: string;
  jurisdiction: string;
  region: string;
  contact_email?: string;
}

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: UserRole;
  authority_id?: number | null;
  authority?: Authority | null;
  is_active: boolean;
  created_at: string;
}

export interface RoadLocation {
  id: number;
  name: string;
  road_category: string;
  road_type: string;
  highway_code?: string | null;
  district?: string | null;
  state?: string | null;
  latitude: number;
  longitude: number;
  geom_wkt: string;
  is_demo: boolean;
}

export interface Intervention {
  id: number;
  code: string;
  location_id: number;
  location: RoadLocation;
  title: string;
  identified_hazard: string;
  severity: "low" | "medium" | "high" | "critical";
  intervention_type: string;
  expected_outcome: string;
  expected_safety_improvement?: string | null;
  responsible_authority_id?: number | null;
  authority_name?: string | null;
  status: string;
  verification_status: string;
  target_completion_date?: string | null;
  actual_completion_date?: string | null;
  inspection_date?: string | null;
  next_inspection_due?: string | null;
  description?: string | null;
  before_image_url?: string | null;
  after_image_url?: string | null;
  traffic_exposure?: string | null;
  is_demo: boolean;
  created_at: string;
  updated_at: string;
  inspections_count: number;
  open_alerts_count: number;
}

export interface EvidenceFile {
  id: number;
  intervention_id: number;
  file_type: "before" | "after" | "inspection";
  original_filename: string;
  stored_filename: string;
  public_url: string;
  content_type: string;
  file_size_bytes: number;
  sha256_hash: string;
  width?: number;
  height?: number;
  evidence_source?: string;
  captured_at?: string | null;
  exif_gps_latitude?: number | null;
  exif_gps_longitude?: number | null;
  exif_gps_present?: boolean;
  gps_trust_note?: string;
  reported_latitude?: number | null;
  reported_longitude?: number | null;
  image_quality_status?: string;
  weather_condition?: string | null;
  lighting_condition?: string | null;
  privacy_note: string;
  uploaded_by_name?: string;
  is_demo: boolean;
  created_at: string;
}

export interface DetectedObject {
  object: string;
  confidence: number;
  visible_condition: string;
  bbox?: number[];
  source: string;
}

export interface AIVerification {
  id: number;
  intervention_id: number;
  intervention_code?: string;
  before_evidence_id?: number | null;
  after_evidence_id?: number | null;
  model_name: string;
  model_version: string;
  model_source?: string;
  dataset_validation_status?: string;
  validated_on_real_indian_roads?: boolean;
  gemini_used: boolean;
  expected_infrastructure: string;
  detected_objects: DetectedObject[];
  verification_status: string;
  overall_condition: string;
  confidence_score: number;
  uncertainty_flags: string[];
  explanation: string;
  recommended_action: string;
  comparison_summary?: {
    viewpoint_aligned: boolean;
    alignment_method?: string;
    homography_inliers?: number;
    viewpoint_match_ratio: number;
    structural_similarity: number;
    color_similarity: number;
    before_target_count: number;
    after_target_count: number;
    before_max_confidence: number;
    after_max_confidence: number;
    before_condition?: string;
    after_condition?: string;
    change_detected: boolean;
    summary: string;
    limitations: string[];
  } | null;
  requires_human_review: boolean;
  human_reviewed_by_name?: string | null;
  human_override_status?: string | null;
  human_review_notes?: string | null;
  reviewed_at?: string | null;
  evidence_sha256?: string | null;
  evidence_source?: string | null;
  evidence_quality_status?: string | null;
  exif_gps_latitude?: number | null;
  exif_gps_longitude?: number | null;
  gps_trust_note?: string | null;
  verification_layers?: Record<string, string> | null;
  is_demo: boolean;
  created_at: string;
}

export interface Inspection {
  id: number;
  intervention_id: number;
  intervention_code?: string;
  intervention_title?: string;
  inspector_id?: number;
  inspector_name?: string;
  inspection_date: string;
  latitude?: number | null;
  longitude?: number | null;
  condition: string;
  notes?: string | null;
  findings?: string | null;
  requires_maintenance: boolean;
  evidence_file_id?: number | null;
  evidence_url?: string | null;
  weather_condition?: string | null;
  lighting_condition?: string | null;
  road_condition?: string | null;
  image_quality?: string | null;
  evidence_provenance?: string | null;
  traffic_volume_vpd?: number | null;
  pedestrian_activity?: string | null;
  gps_accuracy_m?: number | null;
  is_demo: boolean;
  created_at: string;
}

export interface MaintenanceAlert {
  id: number;
  intervention_id: number;
  intervention_code?: string;
  intervention_title?: string;
  location_name?: string;
  inspection_id?: number | null;
  alert_type: string;
  severity: "low" | "medium" | "high" | "critical";
  status: "open" | "acknowledged" | "assigned" | "resolved";
  title: string;
  description: string;
  recommendation?: string | null;
  assigned_to_id?: number | null;
  assigned_to_name?: string | null;
  resolved_at?: string | null;
  is_demo: boolean;
  created_at: string;
  updated_at: string;
}

export interface EffectivenessRecord {
  id: number;
  intervention_id: number;
  period: "before" | "after";
  data_source_type: "measured" | "demo" | "estimated" | "unavailable";
  measurement_window?: string | null;
  avg_speed_kmh?: number | null;
  median_speed_kmh?: number | null;
  p85_speed_kmh?: number | null;
  speed_limit_kmh?: number | null;
  violation_rate_pct?: number | null;
  vehicle_count?: number | null;
  sample_size?: number | null;
  speed_distribution?: Record<string, number> | null;
  time_of_day_window?: string | null;
  traffic_volume_vph?: number | null;
  heavy_vehicle_pct?: number | null;
  weather_condition?: string | null;
  road_geometry_notes?: string | null;
  enforcement_present?: string | null;
  season_label?: string | null;
  study_design?: string | null;
  control_site_name?: string | null;
  control_avg_speed_kmh?: number | null;
  control_p85_speed_kmh?: number | null;
  accident_count?: number | null;
  near_miss_count?: number | null;
  notes?: string | null;
  is_demo: boolean;
}

export interface EffectivenessComparison {
  intervention_id: number;
  intervention_code: string;
  intervention_title: string;
  location_name: string;
  intervention_type: string;
  is_demo: boolean;
  before?: EffectivenessRecord | null;
  after?: EffectivenessRecord | null;
  deltas?: {
    avg_speed_delta_kmh?: number | null;
    median_speed_delta_kmh?: number | null;
    p85_speed_delta_kmh?: number | null;
    violation_rate_delta_pct?: number | null;
    control_adjusted_did_avg_kmh?: number | null;
    accident_delta?: number | null;
    near_miss_delta?: number | null;
  } | null;
}

export interface RiskPriorityItem {
  intervention_id: number;
  code: string;
  title: string;
  location_name: string;
  priority_score: number;
  priority_tier: string;
  disclaimer: string;
  factors: Record<string, unknown>;
}
