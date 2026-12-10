import { ClerkProvider, SignIn } from "@clerk/nextjs";
import { REPORT_DISCLAIMER } from "@/lib/legal/reportDisclaimer";

export default function SignInPage() {
  return (
    <ClerkProvider>
      <div className="flex min-h-screen flex-col items-center justify-center gap-8 bg-warm-white px-6">
        <SignIn />
        <p className="max-w-[42ch] text-center text-[12px] leading-relaxed text-ink-4">
          {REPORT_DISCLAIMER}
        </p>
      </div>
    </ClerkProvider>
  );
}
