import { ShieldAlert } from "lucide-react";

export default function DisclaimerBox({ text }) {
  const message =
    text ||
    "Educational & Experimental Screening Prototype Only: OptiScan screens retinal fundus images for Diabetic Retinopathy and is NOT a medical diagnosis. Displayed percentages are uncalibrated softmax model scores—not clinical probabilities or diagnostic certainty. Always consult a qualified ophthalmologist or healthcare professional for medical evaluation.";

  return (
    <div className="rounded-2xl border border-sky-200 bg-sky-50/75 p-4 text-sky-950">
      <div className="flex items-start gap-3">
        <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-sky-700" />
        <div className="text-sm leading-relaxed">
          <p className="font-semibold text-sky-900">
            Educational Screening Disclaimer
          </p>
          <p className="mt-0.5 text-sky-800">{message}</p>
        </div>
      </div>
    </div>
  );
}
