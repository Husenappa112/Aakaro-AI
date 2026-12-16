import { Page, Section } from "@/components/Page";
import { Disclaimer } from "@/components/Disclaimer";
import { PaidFlow } from "@/features/paid-opinion/PaidFlow";

export const metadata = { title: "Paid specialist opinion" };

export default function PaidSpecialistOpinion() {
  return (
    <Page title="Paid specialist opinion" intro="A qualified specialist reviews your images and answers your question.">
      <Disclaimer />
      <Section title="What is included">
        <ul className="list-disc pl-5">
          <li>Review of your submitted images and question by a verified specialist</li>
          <li>A provisional opinion, with limitations</li>
          <li>Guidance on whether further examination or a biopsy should be considered</li>
          <li>A referral recommendation where appropriate</li>
          <li>A PDF report you can open through a secure link</li>
        </ul>
      </Section>
      <Section title="Fee">
        <p>The fee is shown in the assistant below, together with your total, before you pay.</p>
      </Section>
      <Section title="What you will provide">
        <p>Your WhatsApp number, email address, your question for the specialist, and your images (JPG or PNG).</p>
      </Section>
      <Section title="Guided assistant">
        <p>
          An automated assistant will guide you step by step. It only collects your details and images; it does not
          diagnose or give medical advice, and your case is reviewed by a specialist.
        </p>
      </Section>
      <PaidFlow />
    </Page>
  );
}
