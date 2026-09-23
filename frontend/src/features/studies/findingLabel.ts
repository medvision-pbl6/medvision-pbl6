const vi: Record<string, string> = {
  'Aortic enlargement': 'Giãn động mạch chủ', Atelectasis: 'Xẹp phổi', Calcification: 'Vôi hóa',
  Cardiomegaly: 'Tim to', Consolidation: 'Đông đặc', ILD: 'Bệnh phổi kẽ', Infiltration: 'Thâm nhiễm',
  'Lung Opacity': 'Đám mờ phổi', 'Nodule/Mass': 'Nốt/khối', 'Other lesion': 'Tổn thương khác',
  'Pleural effusion': 'Tràn dịch màng phổi', 'Pleural thickening': 'Dày màng phổi',
  Pneumothorax: 'Tràn khí màng phổi', 'Pulmonary fibrosis': 'Xơ phổi',
}
export function findingLabel(label: string, language: string): string {
  return language.startsWith('vi') && vi[label] ? vi[label] + ' (' + label + ')' : label
}
