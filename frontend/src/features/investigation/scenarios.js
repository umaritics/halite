// Real FAA SDR showcase scenarios curated from the loaded 2,079-record fleet
// (2025 held-out + 2023-2024 corpus) for live investigation and quick diagnosis.

export const SHOWCASE_SCENARIOS = [
  {
    id: '813sk-intercostal',
    tail: '813SK',
    aircraft: 'Bombardier CRJ-900',
    recordCount: 153,
    ata: 'ATA 53 — Fuselage Structure',
    badge: 'CRJ-900 · Corrosion',
    title: '813SK — Aft Cargo Intercostal & Roller Track Corrosion',
    shortLabel: '813SK Cargo Intercostal',
    symptom:
      'CORROSION FOUND ON AFT CARGO FLOOR INTERCOSTAL AND ROLLER TRACK NEAR FS 712 DURING C-CHECK INSPECTION',
    followUps: [
      'Corrosion extends into adjacent frame web and floor stringer attach rivet holes',
      'Moderate exfoliation pitting confirmed; blend-out limits exceeded on intercostal flange',
      'What structural repair or replacement component matches historical 813SK defects?',
    ],
    expectedFocus: 'INTERCOSTAL / STRINGER / ROLLER',
  },
  {
    id: '508ae-seat-track',
    tail: '508AE',
    aircraft: 'Bombardier CRJ-700',
    recordCount: 124,
    ata: 'ATA 25 / 53 — Cabin & Floor Tracks',
    badge: 'CRJ-700 · Floor Track',
    title: '508AE — FWD Cabin Seat Track & Galley Drag Angle Corrosion',
    shortLabel: '508AE Seat Track',
    symptom:
      'CORROSION AND PITTING OBSERVED ON FWD CABIN SEAT TRACK LIP AND FLOOR INTERCOSTAL BELOW GALLEY DRAIN',
    followUps: [
      'Seat track stud holes elongated near galley service door threshold',
      'Moisture intrusion traced to galley seal degradation above floor beam',
      'Check sibling CRJ-700 seat track and slat track structural findings',
    ],
    expectedFocus: 'SEAT TRACK / INTERCOSTAL / SLAT TRACK',
  },
  {
    id: '860nw-door-2l',
    tail: '860NW',
    aircraft: 'Airbus A330-223',
    recordCount: 113,
    ata: 'ATA 52 — Doors & Proximity Sensing',
    badge: 'A330-223 · ECAM Door',
    title: '860NW — Door 2L ECAM Caution & Proximity Sensor Fault',
    shortLabel: '860NW Door 2L ECAM',
    symptom:
      'INTERMITTENT DOOR 2L NOT CLOSED ECAM MESSAGE DURING TAXI OUT; RIGGING AND PROXIMITY TARGET CHECKED',
    followUps: [
      'Proximity sensor target gap measured out of tolerance on Door 2L latch mechanism',
      'Cabin crew reports fault clears after cycling door handle twice',
      'Compare historical A330 Door 2L proximity sensor and control unit replacements',
    ],
    expectedFocus: 'PROXIMITY SENSOR / CONTROL UNIT / DOOR 2L',
  },
];

export function starterPromptsForTail(tail) {
  const key = (tail || '').trim().toUpperCase();
  const match = SHOWCASE_SCENARIOS.find((s) => s.tail.toUpperCase() === key);
  if (match) {
    return [match.symptom, ...match.followUps.slice(0, 2)];
  }
  return [
    'Hydraulic pressure drop observed during taxi with caution light illuminated.',
    SHOWCASE_SCENARIOS[0].symptom,
    SHOWCASE_SCENARIOS[2].symptom,
  ];
}
