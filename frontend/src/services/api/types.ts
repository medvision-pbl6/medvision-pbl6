export interface Page<T> { items: T[]; total: number; page: number; page_size: number }
export interface Patient { id: string; code: string; full_name: string; date_of_birth: string; sex: string; phone: string; address: string; is_active: boolean; user_id: string | null; citizen_id?: string | null; insurance_number?: string | null; citizen_id_masked?: string; insurance_number_masked?: string; emergency_contact_name?: string; emergency_contact_phone?: string; medical_history?: {id: string; description: string}[]; medications?: {id: string; name: string; dose: string}[] }
export interface Study { id: string; code: string; patient_id: string; patient_name?: string; description: string; modality: string; priority: string; status: string; version: number; created_at: string }
export interface Clinical { chief_complaint: string; history: string; notes: string; symptoms: {name: string; duration: string; severity: string}[] }
export interface Laboratory { id: string; test_name: string; value: string; unit: string; reference_range: string; notes: string }
export interface TimelineEvent { id: string; from_state: string; to_state: string; reason: string; created_at: string }
