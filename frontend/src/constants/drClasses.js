// Exact class order matching backend/app/config.py and dr_cnn_model.pth outputs
export const DR_CLASS_ORDER = [
  "Mild",
  "Moderate",
  "No_DR",
  "Proliferate_DR",
  "Severe",
];

export const DR_CLASS_META = {
  No_DR: {
    index: 2,
    label: "No DR",
    fullName: "No Diabetic Retinopathy (No_DR)",
    description:
      "No visible diabetic retinopathy lesions detected in this screening pass.",
    educationalDetail:
      "In diabetic retinopathy grading scales, No_DR indicates an absence of visible microvascular lesions such as microaneurysms, retinal hemorrhages, or exudates on the fundus photograph.",
    guidance:
      "Continue routine annual dilated retinal examinations and regular blood glucose, blood pressure, and lipid monitoring as advised by your clinician.",
    badgeBg: "bg-teal-50 border-teal-200 text-teal-800",
    barColor: "#0d9488",
    dotColor: "bg-teal-500",
  },
  Mild: {
    index: 0,
    label: "Mild",
    fullName: "Mild Non-Proliferative DR (Mild)",
    description:
      "Early microaneurysm indicators characteristic of mild retinal changes.",
    educationalDetail:
      "Mild Non-Proliferative Diabetic Retinopathy (NPDR) is the earliest stage, typically characterized by small balloon-like swellings in tiny retinal blood vessels called microaneurysms.",
    guidance:
      "Arrange a routine comprehensive dilated eye examination with an optometrist or ophthalmologist to confirm retinal status and establish follow-up intervals.",
    badgeBg: "bg-sky-50 border-sky-200 text-sky-800",
    barColor: "#0284c7",
    dotColor: "bg-sky-500",
  },
  Moderate: {
    index: 1,
    label: "Moderate",
    fullName: "Moderate Non-Proliferative DR (Moderate)",
    description:
      "More pronounced retinal vascular changes compared with mild stages.",
    educationalDetail:
      "Moderate NPDR involves more than just microaneurysms—such as small retinal hemorrhages, hard exudates, or cotton-wool spots—reflecting increasing microvascular compromise.",
    guidance:
      "Schedule an ophthalmologic evaluation for detailed fundus inspection and macular assessment (such as OCT) to monitor progression.",
    badgeBg: "bg-amber-50 border-amber-200 text-amber-800",
    barColor: "#d97706",
    dotColor: "bg-amber-500",
  },
  Severe: {
    index: 4,
    label: "Severe",
    fullName: "Severe Non-Proliferative DR (Severe)",
    description:
      "Substantial retinal vascular abnormalities requiring prompt specialist review.",
    educationalDetail:
      "Severe NPDR reflects widespread retinal ischemia with multiple intraretinal hemorrhages, venous beading, or intraretinal microvascular abnormalities (IRMA), carrying higher risk of progression toward proliferative disease.",
    guidance:
      "Seek prompt evaluation by a retina specialist or ophthalmologist for clinical grading and potential preventive management.",
    badgeBg: "bg-orange-50 border-orange-200 text-orange-800",
    barColor: "#ea580c",
    dotColor: "bg-orange-500",
  },
  Proliferate_DR: {
    index: 3,
    label: "Proliferative DR",
    fullName: "Proliferative Diabetic Retinopathy (Proliferate_DR)",
    description:
      "Advanced stage features consistent with neovascular retinal changes.",
    educationalDetail:
      "Proliferative Diabetic Retinopathy (PDR) is an advanced stage in which retinal ischemia stimulates fragile abnormal new blood vessels (neovascularization) that can bleed into the vitreous or threaten central vision.",
    guidance:
      "Consult an ophthalmologist or retina specialist promptly for comprehensive diagnostic evaluation and timely care.",
    badgeBg: "bg-rose-50 border-rose-200 text-rose-800",
    barColor: "#e11d48",
    dotColor: "bg-rose-500",
  },
};

export function getClassMeta(className) {
  return (
    DR_CLASS_META[className] || {
      index: -1,
      label: String(className || "Unknown"),
      fullName: String(className || "Unknown"),
      description: "Diabetic retinopathy classification output.",
      educationalDetail:
        "Review this screening output alongside clinical retinal imaging.",
      guidance: "Consult a qualified ophthalmologist for medical diagnosis.",
      badgeBg: "bg-slate-100 border-slate-200 text-slate-800",
      barColor: "#0284c7",
      dotColor: "bg-slate-500",
    }
  );
}

export function formatPercent(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return "—";
  }
  return `${(Number(value) * 100).toFixed(2)}%`;
}

export function formatTimestamp(isoString) {
  if (!isoString) return "—";
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return isoString;
  return date.toLocaleString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}
