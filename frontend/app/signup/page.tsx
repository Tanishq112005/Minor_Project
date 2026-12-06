import type { Metadata } from 'next';
import { SignupForm } from '@/components/auth/signup-form';

export const metadata: Metadata = {
  title: 'Sign Up | IIIT Bhagalpur',
  description: 'Create a new IIIT Bhagalpur Campus AI account.',
};

export default function SignupPage() {
  return <SignupForm />;
}
