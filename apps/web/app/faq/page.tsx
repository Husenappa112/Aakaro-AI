import { Page } from "@/components/Page";
import { Faq } from "@/components/Faq";
import { FAQS } from "@/lib/content";

export const metadata = { title: "FAQ" };

export default function FaqPage() {
  return (
    <Page title="Frequently asked questions">
      <Faq items={FAQS} />
    </Page>
  );
}
