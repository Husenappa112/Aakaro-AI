import { Page } from "@/components/Page";
import { AuthForm } from "@/components/AuthForm";

export const metadata = { title: "Sign in" };

export default function Login() {
  return (
    <Page title="Sign in">
      <AuthForm mode="login" />
    </Page>
  );
}
