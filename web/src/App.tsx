import type { ReactNode } from 'react';
import { Navigate, Route, Routes } from 'react-router-dom';
import { Shell } from './components/Shell';
import { Loading } from './components/ui';
import { HOME, useAuth } from './lib/auth';
import { ChangePassword } from './pages/account/ChangePassword';
import { AdminDashboard } from './pages/admin/AdminDashboard';
import { Users } from './pages/admin/Users';
import { InventoryDashboard } from './pages/inventory/InventoryDashboard';
import { PrintLabel } from './pages/inventory/PrintLabel';
import { RegisterRoll } from './pages/inventory/RegisterRoll';
import { RollDetail } from './pages/inventory/RollDetail';
import { RollsList } from './pages/inventory/RollsList';
import { AccessRestricted, NotFound } from './pages/NotFound';
import { Planned } from './pages/Planned';
import { ProductionDashboard } from './pages/production/ProductionDashboard';
import { QualityDashboard } from './pages/quality/QualityDashboard';
import { QualityRules } from './pages/quality/QualityRules';
import { SignIn } from './pages/SignIn';

/** Route guard: signed in, and the role has the permission. The server checks again on every request. */
function Guard({ perm, children }: { perm?: string; children: ReactNode }) {
  const { me, loading, can } = useAuth();
  if (loading) return <Loading text="Checking your session…" />;
  if (!me) return <Navigate to="/sign-in" replace />;
  if (perm && !can(perm)) return <AccessRestricted />;
  return <>{children}</>;
}

function Home() {
  const { me, loading } = useAuth();
  if (loading) return <Loading />;
  return <Navigate to={me ? HOME[me.role_name] ?? '/sign-in' : '/sign-in'} replace />;
}

export function App() {
  return (
    <Routes>
      <Route path="/sign-in" element={<SignIn />} />
      <Route path="/inventory/rolls/:code/label" element={<Guard perm="roll.view"><PrintLabel /></Guard>} />
      <Route element={<Guard><Shell /></Guard>}>
        <Route path="/" element={<Home />} />
        {/* Administrator — UC-05 */}
        <Route path="/admin" element={<Guard perm="user.manage"><AdminDashboard /></Guard>} />
        <Route path="/admin/users" element={<Guard perm="user.manage"><Users /></Guard>} />
        <Route path="/admin/hardware" element={<Guard perm="user.manage"><Planned title="Hardware Set-up" useCase="UC-06 Configure and Calibrate Hardware"
          text="Camera and encoder set-up, device tests and calibration need the hardware integration." /></Guard>} />
        {/* Inventory Manager — UC-12 */}
        <Route path="/inventory" element={<Guard perm="roll.view"><InventoryDashboard /></Guard>} />
        <Route path="/inventory/rolls" element={<Guard perm="roll.view"><RollsList /></Guard>} />
        <Route path="/inventory/register" element={<Guard perm="roll.register"><RegisterRoll /></Guard>} />
        <Route path="/inventory/rolls/:code" element={<Guard perm="roll.view"><RollDetail /></Guard>} />
        {/* Quality Inspector — UC-11 */}
        <Route path="/quality" element={<Guard perm="rules.view"><QualityDashboard /></Guard>} />
        <Route path="/quality/rules" element={<Guard perm="rules.view"><QualityRules /></Guard>} />
        <Route path="/quality/flagged" element={<Guard perm="rules.view"><Planned title="Flagged Rolls" useCase="UC-23 Flag Roll for Review"
          text="Rolls with borderline points or low AI confidence are listed here after grading." /></Guard>} />
        <Route path="/quality/review" element={<Guard perm="rules.view"><Planned title="Quality Review" useCase="UC-09 Review Flagged Roll · UC-10 Correct Defect Label"
          text="Review flagged rolls on the Digital Fabric Map and correct defect labels." /></Guard>} />
        <Route path="/quality/reports" element={<Guard perm="dashboard.view"><Planned title="Inspection Reports" useCase="UC-08 View Dashboard and Reports"
          text="Roll reports and production figures are produced by graded inspections." /></Guard>} />
        {/* Production Manager — UC-08 foundation */}
        <Route path="/production" element={<Guard perm="dashboard.view"><ProductionDashboard /></Guard>} />
        <Route path="/production/statistics" element={<Guard perm="dashboard.view"><Planned title="Daily Statistics" useCase="UC-26 Update Production Statistics"
          text="Daily totals per machine: rolls checked, metres checked and defects per 100 m." /></Guard>} />
        <Route path="/production/reports" element={<Guard perm="dashboard.view"><Planned title="Inspection Reports" useCase="UC-25 Generate Inspection Report"
          text="Versioned PDF reports for each graded roll." /></Guard>} />
        <Route path="/production/notifications" element={<Guard perm="dashboard.view"><Planned title="Notifications" useCase="UC-27 Notify High Defect Rate"
          text="Notifications when a machine’s daily defect rate exceeds the maximum." /></Guard>} />
        {/* Every role */}
        <Route path="/account/password" element={<Guard perm="account.self"><ChangePassword /></Guard>} />
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  );
}
