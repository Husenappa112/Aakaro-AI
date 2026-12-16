import { Page, Section } from "@/components/Page";
import { Disclaimer } from "@/components/Disclaimer";

export const metadata = { title: "Medical limitations and safety" };

export default function MedicalLimitations() {
  return (
    <Page title="Medical limitations and safety">
      <Disclaimer />
      <Section title="What AI results are">
        <p>
          AI results are preliminary information. They are not a definitive diagnosis and do not replace an
          examination, histopathology, a biopsy or specialist judgment.
        </p>
      </Section>
      <Section title="A reassuring result is not clearance">
        <p>
          A result that suggests low concern does not mean a problem is harmless. If you have a sore that does not
          heal, a lump, a white or red patch, unexplained bleeding, swelling or pain, see a dentist or doctor promptly.
        </p>
      </Section>
      <Section title="Image limits">
        <p>
          Only mouth photographs and dental X-rays (intraoral or OPG) in JPG or PNG are supported. Poor-quality or
          unsuitable images may not receive a result.
        </p>
      </Section>
      <Section title="Specialist opinions">
        <p>
          A specialist opinion is based only on the images and information you submit, so it has limits too. Where
          needed, it will recommend further examination, a biopsy or a referral.
        </p>
      </Section>
      <Section title="Emergencies">
        <p>If you have severe pain, trouble breathing or swallowing, or heavy bleeding, seek emergency care immediately.</p>
      </Section>
    </Page>
  );
}
