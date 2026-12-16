import { Page, Section } from "@/components/Page";
import { Disclaimer } from "@/components/Disclaimer";

export const metadata = { title: "How it works" };

const FREE = ["Open the free opinion page", "Give consent and upload your images", "AI analysis runs on the server", "Read the preliminary result on screen"];
const PAID = [
  "Choose the specialist opinion",
  "Pay the fee shown before you pay",
  "Enter your WhatsApp number and email",
  "Write your question for the specialist",
  "Upload your images",
  "Submit your case and receive a case ID",
];

function Steps({ items }: { items: string[] }) {
  return (
    <ol className="list-decimal space-y-1 pl-5">
      {items.map((s) => (
        <li key={s}>{s}</li>
      ))}
    </ol>
  );
}

export default function HowItWorks() {
  return (
    <Page title="How it works" intro="Two separate services. The free one never includes a specialist.">
      <Section title="Free AI opinion">
        <Steps items={FREE} />
      </Section>
      <Section title="Paid specialist opinion">
        <Steps items={PAID} />
        <p>
          Your case is stored so a specialist can review it. You will see a confirmation and the expected response
          time.
        </p>
      </Section>
      <Section title="What the specialist does">
        <p>
          A verified specialist reviews your images and question, then records a provisional opinion, whether a biopsy
          should be considered, and any referral. They may also offer a teleconsultation or appointment link.
        </p>
      </Section>
      <Section title="Your report">
        <p>
          Results appear on screen. A PDF report is available through a secure, expiring link, and a WhatsApp
          notification with that link is planned. The report also stays on your case page.
        </p>
      </Section>
      <Disclaimer />
    </Page>
  );
}
