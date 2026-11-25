export interface Department { id: string; code: string; name_vi: string; name_en: string; kind?: string; rooms: Room[] }
export interface Room { id: string; department_id: string; floor_id: string; code: string; name: string; room_type: string }
export interface PatientRecord { id: string; code: string; full_name: string; date_of_birth: string; phone: string; citizen_id: string; insurance_number: string }
export interface DiagnosticAttachment {
  id: string
  title: string
  mime_type: string
  size_bytes: number
}
export interface EncounterStudy {
  id: string
  code: string
  status: string
  diagnostic_order_item_id?: string | null
  modality?: string
  description?: string
  priority?: string
  report_version?: { id: string; number: number; status?: string; signed_at?: string | null; released_at?: string | null; content: string } | null
}
export interface Encounter {
  id: string
  code: string
  patient_id: string
  patient_name?: string
  reason_for_visit: string
  status: string
  priority: string
  room_id?: string
  initial_symptoms?: string
  symptom_duration?: string
  physical_examination?: string
  vital_signs?: string
  initial_notes?: string
  organ_system?: string
  patient?: PatientRecord
  tickets?: QueueTicket[]
  diagnostic_items?: Array<{
    id: string
    status: string
    service: Service
    result?: { value: string; unit: string; reference_range: string; flag: string; notes: string } | null
    attachments?: DiagnosticAttachment[]
  }>
  studies?: EncounterStudy[]
  diagnoses?: Array<{ id: string; code: string; name: string; notes: string }>
  prescription?: { id: string; created_at: string } | null
  prescription_items?: Array<{ id: string; medication: string; strength: string; dose: string; frequency: string; duration: string; quantity: number; form?: string; route?: string; instructions?: string; dispensed?: boolean }>
  care_instruction?: { activity_advice?: string; diet_advice?: string; follow_up?: string; warning_signs?: string; notes?: string } | null
  invoice?: { id: string; total: string; paid_amount: string; status: string; payment_method?: string } | null
  medical_history?: Array<{ description?: string; condition?: string; notes?: string }>
  current_medications?: Array<{ name: string; dose?: string; frequency?: string }>
  previous_encounters?: Array<{ id: string; code: string; created_at?: string; reason_for_visit: string; status: string; final_diagnosis?: { code?: string; name?: string; notes?: string } | string | null; medications?: string[] }>
  events?: Array<{ id: string; from_state?: string | null; to_state?: string; from_status?: string | null; to_status?: string; actor_name?: string | null; reason?: string | null; note?: string | null; created_at: string }>
}
export interface QueueTicket { id: string; encounter_id: string; room_id: string; ticket_number: string; sequence_number: number; status: string; patient_name?: string; patient_age?: number; reason_for_visit?: string; encounter_code?: string; priority?: string; created_at?: string; transfer_reason?: string; queue_kind?: string }
export interface Service { id: string; code: string; name_vi: string; name_en: string; category: string; default_department_id?: string; default_room_id?: string; unit?: string; reference_range?: string; price: string }
export interface DiagnosticItem {
  id: string
  status: string
  encounter_code: string
  patient_name: string
  service: Service
  order: { encounter_id: string }
  study?: { id: string; code: string; status: string } | null
  result?: { value: string; unit: string; reference_range: string; flag: string; notes: string } | null
}
export interface Invoice { id: string; encounter_code: string; patient_name: string; total: string; paid_amount: string; outstanding_amount?: string; status: string; items?: Array<{ id: string; description: string; quantity: number; unit_price: string; amount?: string }>; location?: { room: string; room_id: string; ticket_number: string; ticket_id: string; ticket_status: string } | null }
export interface Dispense { id: string; encounter_code: string; patient_name: string; status: string; items: Array<{ id: string; medication: string; strength: string; dose: string; frequency: string; duration: string; quantity: number; dispensed: boolean }> }
