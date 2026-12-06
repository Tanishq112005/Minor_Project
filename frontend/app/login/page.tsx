import type { Metadata } from 'next';
import { LoginForm } from '@/components/auth/login-form';

export const metadata: Metadata = {
  title: 'Log In | Mitra AI',
  description: 'Sign in to access your Mitra AI account.',
};

export default function LoginPage() {
  return <LoginForm />;
}
