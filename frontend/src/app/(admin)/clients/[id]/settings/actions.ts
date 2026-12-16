// frontend/src/app/clients/[id]/settings/actions.ts
"use server"

import { revalidatePath } from "next/cache"
import { updateClient, upsertTrafficSnapshot, generateShareToken, revokeShareToken, uploadClientLogo, syncGa4Traffic, generateAssessment, acceptAssessment, getAssessmentStatus } from "@/lib/api"
import type { AssessmentDimension, ClientPlan, CustomQuestion, Platform } from "@/types"

export async function updateClientAction(
  id: string,
  data: {
    name?: string
    brand_aliases?: string[]
    legal_name?: string | null
    registration_number?: string | null
    website?: string
    industry?: string
    buyer_term?: string | null
    custom_questions?: CustomQuestion[]
    description?: string
    target_audience?: string
    city?: string
    state?: string
    country?: string
    phone?: string
    contact_email?: string
    logo_url?: string
    brand_authority_score?: number
    brand_authority_evidence?: string
    content_quality_score?: number
    content_quality_evidence?: string
    score_drop_threshold?: number
    scan_cadence_days?: number
    avg_deal_value_rm?: number | null
    visitor_to_lead_pct?: number
    lead_to_customer_pct?: number
    enabled_platforms?: Platform[]
    ga4_property_id?: string | null
    industry_pack?: string | null
    industry_subcategory?: string | null
    // Control field, never persisted: the API returns 409 with an impact
    // preview when an already-chosen pack is switched without it.
    confirm_pack_change?: boolean
    benchmark_opt_out?: boolean
    win_notifications_enabled?: boolean
    auto_scan_enabled?: boolean
    plan?: ClientPlan | null
  },
) {
  const client = await updateClient(id, data)
  revalidatePath(`/clients/${id}`)
  revalidatePath("/clients")
  return client
}

export async function syncGa4TrafficAction(id: string) {
  const report = await syncGa4Traffic(id)
  revalidatePath(`/clients/${id}`)
  revalidatePath(`/clients/${id}/settings`)
  return report
}

export async function uploadClientLogoAction(id: string, formData: FormData) {
  const client = await uploadClientLogo(id, formData)
  revalidatePath(`/clients/${id}`)
  revalidatePath(`/clients/${id}/settings`)
  return client
}

export async function updateTrafficAction(id: string, period: string, ai_visitors: number) {
  const snapshot = await upsertTrafficSnapshot(id, { period, ai_visitors })
  revalidatePath(`/clients/${id}`)
  revalidatePath(`/clients/${id}/settings`)
  return snapshot
}

export async function generateShareLinkAction(id: string, expiresInDays: number | null = null) {
  const token = await generateShareToken(id, expiresInDays)
  revalidatePath(`/clients/${id}`)
  revalidatePath(`/clients/${id}/settings`)
  return token
}

export async function revokeShareLinkAction(id: string) {
  await revokeShareToken(id)
  revalidatePath(`/clients/${id}`)
  revalidatePath(`/clients/${id}/settings`)
}

export async function saveInternalNotesAction(clientId: string, notes: string) {
  await updateClient(clientId, { internal_notes: notes })
  revalidatePath(`/clients/${clientId}`)
  revalidatePath(`/clients/${clientId}/settings`)
}

// Assisted scoring runs here, not in the client component. lib/api.ts reads
// ADMIN_API_KEY and API_BASE_URL, which only exist on the server — importing it
// from "use client" code shipped a browser fetch to http://localhost:8000 that
// CSP blocked outright, so Generate assessment could never succeed in prod.
export async function generateAssessmentAction(
  clientId: string,
  dimension: AssessmentDimension,
) {
  return generateAssessment(clientId, dimension)
}

export async function acceptAssessmentAction(
  clientId: string,
  dimension: AssessmentDimension,
  review: {
    finalScore: number | null
    bullets?: string[] | null
    reason?: string | null
    points?: Record<string, number> | null
  },
) {
  const saved = await acceptAssessment(clientId, dimension, review)
  revalidatePath(`/clients/${clientId}`)
  revalidatePath(`/clients/${clientId}/settings`)
  revalidatePath("/home")
  return saved
}

export async function assessmentStatusAction(clientId: string) {
  return getAssessmentStatus(clientId)
}
