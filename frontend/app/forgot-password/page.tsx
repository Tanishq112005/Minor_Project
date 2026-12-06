import type { Metadata } from 'next';
import { ForgotPasswordForm } from '@/components/auth/forgot-password-form';

export const metadata: Metadata = {
  title: 'Reset Password | Mitra AI',
  description: 'Reset your Mitra AI account password.',
};

export default function ForgotPasswordPage() {
  return <ForgotPasswordForm />;
}
