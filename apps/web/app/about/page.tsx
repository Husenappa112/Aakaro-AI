import { Page, Section } from "@/components/Page";
import { Disclaimer } from "@/components/Disclaimer";

export const metadata = { title: "About" };

export default function About() {
  return (
    <Page title="About AaKaro AI" intro="An AI-assisted oral image opinion and specialist consultation platform in the field of Oral Pathology.">
      <Section title="Why it exists">
        <p>
          The aim is to make oral images easier to submit, triage and review, while always making it clear which
          information comes from automated analysis and which comes from a qualified specialist.
        </p>
      </Section>
      <Section title="Origin">
        <p>The concept was proposed by Dr Abhishek Bhadranna.</p>
      </Section>
      <Section title="Where the project stands">
        <p>
          AaKaro AI is under development. It is a concept being built step by step and is not a validated diagnostic
          product. Team, specialist and credential information will be published here only once it is confirmed.
        </p>
      </Section>
      <Disclaimer />
    </Page>
  );
}
