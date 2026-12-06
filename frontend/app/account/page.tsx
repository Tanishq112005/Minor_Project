import type { Metadata } from 'next';
import { AccountSecurityForm } from '@/components/auth/account-security-form';

export const metadata: Metadata = {
  title: 'Account & Security | Mitra AI',
  description:
    'Verify your password, change your password, and manage your Mitra AI session.',
};

export default function AccountPage() {
  return <AccountSecurityForm />;
}
