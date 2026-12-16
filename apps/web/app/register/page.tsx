import { Page } from "@/components/Page";
import { AuthForm } from "@/components/AuthForm";

export const metadata = { title: "Create an account" };

export default function Register() {
  return (
    <Page title="Create an account" intro="An account lets you keep your cases and reports private.">
      <AuthForm mode="register" />
    </Page>
  );
}
