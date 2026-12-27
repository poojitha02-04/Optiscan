export default function Footer() {
  return (
    <footer className="mt-auto border-t border-slate-200 bg-white">
      <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-2 px-4 py-5 text-xs text-slate-500 sm:flex-row sm:px-6 lg:px-8">
        <p className="font-medium text-slate-600">
          OptiScan – Diabetic Retinopathy Screening System
        </p>
        <p>
          Educational AI screening prototype for Diabetic Retinopathy. Softmax
          outputs are uncalibrated model scores, not a medical diagnosis.
        </p>
      </div>
    </footer>
  );
}
