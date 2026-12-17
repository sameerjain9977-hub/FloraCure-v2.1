import React, { useState } from 'react';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { Sprout, Lock, Mail, AlertCircle, ArrowRight } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { extractApiError } from '../../services/api';
import { Button } from '../../components/ui/Button';
import { Input } from '../../components/ui/Input';
import { Card, CardContent } from '../../components/ui/Card';

export default function LoginPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const { login } = useAuth();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const explicitFrom = location.state?.from?.pathname || null;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);

    try {
      const loggedInUser = await login(email, password);
      const target = explicitFrom || (loggedInUser?.role === 'admin' ? '/admin' : '/');
      navigate(target, { replace: true });
    } catch (err) {
      setError(extractApiError(err, 'Invalid email or password. Please try again.'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-botanical-canvas flex items-center justify-center p-4">
      <div className="max-w-md w-full space-y-6">
        <div className="text-center">
          <Link to="/" className="inline-flex items-center space-x-2.5 mb-3">
            <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-[#174C35] to-[#27834A] flex items-center justify-center text-white shadow-botanical">
              <Sprout className="w-7 h-7 text-[#A8CDB4]" />
            </div>
            <span className="text-2xl font-extrabold tracking-tight text-[#174C35] dark:text-white">
              FloraCure
            </span>
          </Link>
          <h2 className="text-xl font-extrabold text-[#193529] dark:text-white tracking-tight">
            Sign in to your account
          </h2>
          <p className="text-xs text-[#718477] dark:text-sage-300 mt-1">
            Access your plant scans, personal herb garden, and AI botanical assistant
          </p>
        </div>

        <Card variant="elevated">
          <CardContent className="p-6 sm:p-8">
            {error && (
              <div className="mb-4 p-3 bg-rose-50/90 dark:bg-rose-950/50 border border-rose-200 dark:border-rose-800 text-rose-800 dark:text-rose-200 text-xs rounded-xl flex items-center space-x-2">
                <AlertCircle className="w-4 h-4 text-rose-600 flex-shrink-0" />
                <span>{error}</span>
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              <Input
                label="Email Address"
                type="email"
                required
                autoComplete="email"
                placeholder="you@domain.com"
                icon={Mail}
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />

              <Input
                label="Password"
                type="password"
                required
                autoComplete="current-password"
                placeholder="••••••••"
                icon={Lock}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />

              <div className="flex items-center justify-end">
                <Link
                  to="/forgot-password"
                  className="text-xs font-semibold text-[#27834A] dark:text-[#A8CDB4] hover:underline"
                >
                  Forgot password?
                </Link>
              </div>

              <Button
                type="submit"
                size="lg"
                className="w-full"
                loading={submitting}
              >
                {submitting ? 'Authenticating...' : 'Sign In'}
              </Button>
            </form>

            <div className="mt-6 pt-5 border-t border-[#174C35]/10 dark:border-botanical-800 text-center text-xs text-[#718477] dark:text-sage-300">
              Don't have an account yet?{' '}
              <Link
                to="/register"
                className="font-semibold text-[#27834A] dark:text-[#A8CDB4] hover:underline inline-flex items-center"
              >
                <span>Create account</span>
                <ArrowRight className="w-3 h-3 ml-1" />
              </Link>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
