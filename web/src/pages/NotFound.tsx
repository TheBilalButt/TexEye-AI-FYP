import { Link } from 'react-router-dom';
import { Compass, ShieldAlert } from 'lucide-react';
import { Card, EmptyState } from '../components/ui';
import { HOME, useAuth } from '../lib/auth';

export function NotFound() {
  const { me } = useAuth();
  return <Card><EmptyState icon={Compass} title="Page not found"
    action={<Link className="btn btn-secondary" to={me ? HOME[me.role_name] ?? '/' : '/sign-in'}>Go to your dashboard</Link>} /></Card>;
}

export function AccessRestricted() {
  const { me } = useAuth();
  return <Card><EmptyState icon={ShieldAlert} title="Access restricted"
    text="Your role does not include this function."
    action={<Link className="btn btn-secondary" to={me ? HOME[me.role_name] ?? '/' : '/sign-in'}>Go to your dashboard</Link>} /></Card>;
}
