import type { Metadata } from 'next';
import { ForgotPasswordForm } from '@/components/auth/forgot-password-form';

export const metadata: Metadata = {
  title: 'Reset Password | IIIT Bhagalpur',
  description: 'Reset your IIIT Bhagalpur Campus AI account password.',
};

export default function ForgotPasswordPage() {
  return <ForgotPasswordForm />;
}
