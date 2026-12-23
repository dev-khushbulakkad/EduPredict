export const DEFAULT_STUDENT_FORM = {
  age: 17,
  sex: "F",
  school: "GP",
  address: "U",
  famsize: "GT3",
  Pstatus: "T",
  Medu: 3,
  Fedu: 2,
  Mjob: "services",
  Fjob: "other",
  reason: "course",
  guardian: "mother",
  traveltime: 1,
  studytime: 2,
  failures: 0,
  absences: 4,
  schoolsup: "no",
  famsup: "yes",
  paid: "no",
  activities: "yes",
  nursery: "yes",
  higher: "yes",
  internet: "yes",
  romantic: "no",
  famrel: 4,
  freetime: 3,
  goout: 3,
  Dalc: 1,
  Walc: 2,
  health: 4,
};

export const FORM_SECTIONS = [
  {
    id: "academic",
    title: "Academic & Attendance Profile",
    description: "Core study habits, past class failures, and attendance.",
    fields: [
      { name: "studytime", label: "Weekly Study Time", type: "select", options: [
        { value: 1, label: "1 — Less than 2 hours" },
        { value: 2, label: "2 — 2 to 5 hours" },
        { value: 3, label: "3 — 5 to 10 hours" },
        { value: 4, label: "4 — More than 10 hours" },
      ], isInt: true, min: 1, max: 4 },
      { name: "failures", label: "Past Class Failures", type: "number", min: 0, max: 4, helper: "0 to 4 per UCI spec (Math dataset max is 3)" },
      { name: "absences", label: "School Absences", type: "number", min: 0, max: 93, helper: "0 to 93 total absences" },
      { name: "higher", label: "Higher Education Goal", type: "select", options: [
        { value: "yes", label: "Yes — plans higher education" },
        { value: "no", label: "No" },
      ]},
      { name: "schoolsup", label: "Extra School Support", type: "select", options: [
        { value: "no", label: "No" },
        { value: "yes", label: "Yes" },
      ]},
      { name: "paid", label: "Extra Paid Math Classes", type: "select", options: [
        { value: "no", label: "No" },
        { value: "yes", label: "Yes" },
      ]},
    ],
  },
  {
    id: "demographics",
    title: "Student & School Context",
    description: "Student age, school, residence, and commute.",
    fields: [
      { name: "age", label: "Student Age", type: "number", min: 15, max: 22, helper: "15 to 22 years" },
      { name: "sex", label: "Gender", type: "select", options: [
        { value: "F", label: "Female (F)" },
        { value: "M", label: "Male (M)" },
      ]},
      { name: "school", label: "School", type: "select", options: [
        { value: "GP", label: "Gabriel Pereira (GP)" },
        { value: "MS", label: "Mousinho da Silveira (MS)" },
      ]},
      { name: "address", label: "Home Address Type", type: "select", options: [
        { value: "U", label: "Urban (U)" },
        { value: "R", label: "Rural (R)" },
      ]},
      { name: "traveltime", label: "Home-to-School Travel Time", type: "select", options: [
        { value: 1, label: "1 — < 15 min" },
        { value: 2, label: "2 — 15 to 30 min" },
        { value: 3, label: "3 — 30 min to 1 hour" },
        { value: 4, label: "4 — > 1 hour" },
      ], isInt: true, min: 1, max: 4 },
      { name: "reason", label: "Reason for Choosing School", type: "select", options: [
        { value: "course", label: "Course preference" },
        { value: "home", label: "Close to home" },
        { value: "reputation", label: "School reputation" },
        { value: "other", label: "Other" },
      ]},
    ],
  },
  {
    id: "family",
    title: "Family Background & Support",
    description: "Parental education, occupation, guardian, and family support.",
    fields: [
      { name: "Medu", label: "Mother's Education", type: "select", options: [
        { value: 0, label: "0 — None" },
        { value: 1, label: "1 — Primary (4th grade)" },
        { value: 2, label: "2 — 5th to 9th grade" },
        { value: 3, label: "3 — Secondary education" },
        { value: 4, label: "4 — Higher education" },
      ], isInt: true, min: 0, max: 4 },
      { name: "Fedu", label: "Father's Education", type: "select", options: [
        { value: 0, label: "0 — None" },
        { value: 1, label: "1 — Primary (4th grade)" },
        { value: 2, label: "2 — 5th to 9th grade" },
        { value: 3, label: "3 — Secondary education" },
        { value: 4, label: "4 — Higher education" },
      ], isInt: true, min: 0, max: 4 },
      { name: "Mjob", label: "Mother's Occupation", type: "select", options: [
        { value: "services", label: "Services" },
        { value: "teacher", label: "Teacher" },
        { value: "health", label: "Health" },
        { value: "at_home", label: "At Home" },
        { value: "other", label: "Other" },
      ]},
      { name: "Fjob", label: "Father's Occupation", type: "select", options: [
        { value: "other", label: "Other" },
        { value: "services", label: "Services" },
        { value: "teacher", label: "Teacher" },
        { value: "health", label: "Health" },
        { value: "at_home", label: "At Home" },
      ]},
      { name: "guardian", label: "Primary Guardian", type: "select", options: [
        { value: "mother", label: "Mother" },
        { value: "father", label: "Father" },
        { value: "other", label: "Other" },
      ]},
      { name: "famsize", label: "Family Size", type: "select", options: [
        { value: "GT3", label: "Greater than 3 (GT3)" },
        { value: "LE3", label: "3 or less (LE3)" },
      ]},
      { name: "Pstatus", label: "Parent Cohabitation Status", type: "select", options: [
        { value: "T", label: "Living Together (T)" },
        { value: "A", label: "Apart (A)" },
      ]},
      { name: "famsup", label: "Family Educational Support", type: "select", options: [
        { value: "yes", label: "Yes" },
        { value: "no", label: "No" },
      ]},
      { name: "famrel", label: "Family Relationship Quality (1–5)", type: "number", min: 1, max: 5, helper: "1 = very bad, 5 = excellent" },
      { name: "nursery", label: "Attended Nursery School", type: "select", options: [
        { value: "yes", label: "Yes" },
        { value: "no", label: "No" },
      ]},
    ],
  },
  {
    id: "lifestyle",
    title: "Lifestyle, Activities & Wellbeing",
    description: "Internet access, extracurriculars, social habits, and health.",
    fields: [
      { name: "internet", label: "Home Internet Access", type: "select", options: [
        { value: "yes", label: "Yes" },
        { value: "no", label: "No" },
      ]},
      { name: "activities", label: "Extracurricular Activities", type: "select", options: [
        { value: "yes", label: "Yes" },
        { value: "no", label: "No" },
      ]},
      { name: "romantic", label: "In a Romantic Relationship", type: "select", options: [
        { value: "no", label: "No" },
        { value: "yes", label: "Yes" },
      ]},
      { name: "freetime", label: "Free Time After School (1–5)", type: "number", min: 1, max: 5, helper: "1 = very low, 5 = very high" },
      { name: "goout", label: "Going Out With Friends (1–5)", type: "number", min: 1, max: 5, helper: "1 = very low, 5 = very high" },
      { name: "Dalc", label: "Workday Alcohol Consumption (1–5)", type: "number", min: 1, max: 5, helper: "1 = very low, 5 = very high" },
      { name: "Walc", label: "Weekend Alcohol Consumption (1–5)", type: "number", min: 1, max: 5, helper: "1 = very low, 5 = very high" },
      { name: "health", label: "Current Health Status (1–5)", type: "number", min: 1, max: 5, helper: "1 = very bad, 5 = very good" },
    ],
  },
];

const ALL_FIELDS = FORM_SECTIONS.flatMap((section) => section.fields);

export function validateStudentForm(values) {
  const errors = {};
  for (const field of ALL_FIELDS) {
    const raw = values[field.name];
    if (raw === "" || raw === null || raw === undefined) {
      errors[field.name] = `${field.label} is required.`;
      continue;
    }
    if (field.type === "number" || field.isInt) {
      const num = Number(raw);
      if (!Number.isInteger(num)) {
        errors[field.name] = `${field.label} must be a whole number.`;
      } else if (num < field.min || num > field.max) {
        errors[field.name] = `${field.label} must be between ${field.min} and ${field.max}.`;
      }
    } else if (field.options) {
      const allowed = field.options.map((opt) => opt.value);
      if (!allowed.includes(raw)) {
        errors[field.name] = `Invalid selection for ${field.label}.`;
      }
    }
  }
  return errors;
}

export function normalizeStudentPayload(values) {
  const payload = {};
  for (const field of ALL_FIELDS) {
    payload[field.name] =
      field.type === "number" || field.isInt
        ? Number(values[field.name])
        : values[field.name];
  }
  return payload;
}

export const SCORE_BAND_NOTE =
  "Score bands are illustrative advisory interpretations, not official or validated academic classifications.";

export function interpretPredictedScore(score) {
  const value = Number(score);
  if (value >= 16) return { label: "High Projected Range", tone: "success" };
  if (value >= 12) return { label: "Moderate-High Projected Range", tone: "accent" };
  if (value >= 10) return { label: "Moderate Projected Range", tone: "primary" };
  return { label: "Additional Support May Help", tone: "warning" };
}
