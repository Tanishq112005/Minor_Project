import type { Metadata } from 'next';
import { AccountSecurityForm } from '@/components/auth/account-security-form';

export const metadata: Metadata = {
  title: 'Account & Security | IIIT Bhagalpur',
  description:
    'Verify your password, change your password, and manage your IIIT Bhagalpur Campus AI session.',
};

export default function AccountPage() {
  return <AccountSecurityForm />;
}
