import type { Metadata } from 'next';
import { SignupForm } from '@/components/auth/signup-form';

export const metadata: Metadata = {
  title: 'Sign Up | Mitra AI',
  description: 'Create a new Mitra AI account.',
};

export default function SignupPage() {
  return <SignupForm />;
}
