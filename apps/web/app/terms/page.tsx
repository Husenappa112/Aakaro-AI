import { Page, Section, Draft } from "@/components/Page";

export const metadata = { title: "Terms and conditions" };

export default function Terms() {
  return (
    <Page title="Terms and conditions">
      <Draft>Working draft only. Final terms require legal review before the service is offered to the public.</Draft>
      <Section title="The service">
        <p>
          The free AI opinion gives preliminary, AI-generated information. The paid specialist opinion is written by a
          qualified specialist. The two services are separate.
        </p>
      </Section>
      <Section title="Not medical advice or diagnosis">
        <p>
          Nothing on this platform replaces an in-person examination, histopathology, a biopsy or professional medical
          advice. See the medical limitations page.
        </p>
      </Section>
      <Section title="Fees and refunds">
        <p>The fee and refund terms are to be confirmed by the project owner and will be shown before payment.</p>
      </Section>
    </Page>
  );
}
