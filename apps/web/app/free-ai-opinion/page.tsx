import { Page, Section } from "@/components/Page";
import { Disclaimer } from "@/components/Disclaimer";
import { IMAGE_TYPES } from "@/lib/content";
import { FreeOpinionFlow } from "@/features/free-opinion/FreeOpinionFlow";

export const metadata = { title: "Free AI opinion" };

export default function FreeAiOpinion() {
  return (
    <Page title="Free AI opinion" intro="Upload an oral image and read AI-generated preliminary information. No specialist is included.">
      <Disclaimer />
      <Section title="Accepted images">
        <ul className="list-disc pl-5">
          {IMAGE_TYPES.map((t) => (
            <li key={t}>{t}</li>
          ))}
        </ul>
        <p>JPG and PNG only. Unclear or unsuitable images will not be given a forced result.</p>
      </Section>
      <Section title="What you will see">
        <p>
          A case reference, the image-quality status, AI observations, limitations and recommended next steps. If
          something looks suspicious or uncertain, you will be told to see a clinician.
        </p>
      </Section>
      <Section title="Before you upload">
        <p>You will be asked to read the privacy notice and give consent before any image is uploaded or processed.</p>
      </Section>
      <FreeOpinionFlow />
    </Page>
  );
}
