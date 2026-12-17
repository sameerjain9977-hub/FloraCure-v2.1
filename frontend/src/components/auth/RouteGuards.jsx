import React from 'react';
import { Link, Navigate, useLocation } from 'react-router-dom';
import { ShieldAlert, ArrowLeft } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { LoadingSkeleton } from '../ui/LoadingSkeleton';
import { Card } from '../ui/Card';
import { Button } from '../ui/Button';

export function ProtectedRoute({ children }) {
  const { isAuthenticated, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="p-8 max-w-xl mx-auto space-y-4">
        <LoadingSkeleton lines={4} />
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  return children;
}

export function GuestRoute({ children }) {
  const { isAuthenticated, isAdmin, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="p-8 max-w-xl mx-auto space-y-4">
        <LoadingSkeleton lines={4} />
      </div>
    );
  }

  if (isAuthenticated) {
    const fromPath = location.state?.from?.pathname;
    return <Navigate to={fromPath || (isAdmin ? '/admin' : '/')} replace />;
  }

  return children;
}

export function AdminRoute({ children }) {
  const { isAuthenticated, isAdmin, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="p-8 max-w-xl mx-auto space-y-4">
        <LoadingSkeleton lines={4} />
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  if (!isAdmin) {
    return (
      <div className="max-w-lg mx-auto py-12 px-4">
        <Card variant="elevated" className="p-7 text-center space-y-4">
          <div className="w-14 h-14 rounded-2xl bg-rose-50 dark:bg-rose-950/50 border border-rose-200 dark:border-rose-800 text-rose-600 dark:text-rose-300 flex items-center justify-center mx-auto">
            <ShieldAlert className="w-7 h-7" />
          </div>
          <div className="space-y-1.5">
            <h1 className="text-xl font-extrabold text-[#174C35] dark:text-white">
              Administrator Access Required
            </h1>
            <p className="text-xs sm:text-sm text-[#718477] dark:text-sage-300 leading-relaxed">
              This section is reserved strictly for authorized FloraCure administrators. Standard accounts do not have access to system administration or moderation controls.
            </p>
          </div>
          <div className="pt-2 flex justify-center">
            <Link to="/">
              <Button icon={ArrowLeft}>Return to Dashboard</Button>
            </Link>
          </div>
        </Card>
      </div>
    );
  }

  return children;
}
