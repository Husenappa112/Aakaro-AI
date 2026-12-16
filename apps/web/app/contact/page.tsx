import { Page, Draft } from "@/components/Page";

export const metadata = { title: "Contact" };

export default function Contact() {
  return (
    <Page title="Contact us" intro="Questions about the platform or your case.">
      <Draft>
        Official contact details (email, phone, address) have not been supplied yet and will be published here once the
        project owner confirms them. No contact form is offered until a monitored inbox exists.
      </Draft>
      <p className="max-w-prose">
        If you have a medical concern, please contact a dentist or doctor directly instead of waiting for a reply.
      </p>
    </Page>
  );
}
