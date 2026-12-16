import { Page, Section, Draft } from "@/components/Page";

export const metadata = { title: "Privacy policy" };

export default function Privacy() {
  return (
    <Page title="Privacy policy">
      <Draft>This is a working draft for review. It is not final and has not been approved by a legal or privacy adviser.</Draft>
      <Section title="What we plan to collect">
        <p>
          Images you upload, your clinical question, your WhatsApp number and email (paid service), payment status, and
          records of your consent.
        </p>
      </Section>
      <Section title="How it is protected">
        <p>
          Images are planned to be stored in private, encrypted storage with short-lived access links. Access is limited
          by role: specialists see only cases assigned to them, and access is logged.
        </p>
      </Section>
      <Section title="Your consent and choices">
        <p>
          You give consent before any upload or processing. Optional WhatsApp messages and any research use will need
          separate consent. You will be able to withdraw consent and request deletion.
        </p>
      </Section>
      <Section title="External AI services">
        <p>
          Images will not be sent to external AI providers until the project's data governance and clinical leads
          approve it and the provider terms allow it.
        </p>
      </Section>
    </Page>
  );
}
