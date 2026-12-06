import type { Metadata } from 'next';
import { LoginForm } from '@/components/auth/login-form';

export const metadata: Metadata = {
  title: 'Log In | IIIT Bhagalpur',
  description: 'Sign in to access your IIIT Bhagalpur Campus AI account.',
};

export default function LoginPage() {
  return <LoginForm />;
}
