import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { Sprout, Mail, AlertCircle, CheckCircle, ArrowLeft } from 'lucide-react';
import { forgotPassword } from '../../services/auth';
import { Button } from '../../components/ui/Button';
import { Input } from '../../components/ui/Input';
import { Card, CardContent } from '../../components/ui/Card';

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);

    try {
      const data = await forgotPassword(email);
      setResult(data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to dispatch reset request.');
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
            Reset your password
          </h2>
          <p className="text-xs text-[#718477] dark:text-sage-300 mt-1">
            Enter your registered email to receive a secure recovery token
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

            {result ? (
              <div className="space-y-4">
                <div className="p-4 glass-tint-emerald text-[#174C35] dark:text-emerald-200 rounded-2xl text-xs space-y-2">
                  <div className="flex items-center space-x-2 font-bold">
                    <CheckCircle className="w-5 h-5 text-[#27834A]" />
                    <span>Password Reset Dispatched</span>
                  </div>
                  <p className="leading-relaxed">{result.message}</p>
                </div>

                {result.reset_token && (
                  <div className="p-3 bg-amber-50/90 border border-amber-200 text-amber-900 rounded-xl text-xs">
                    <p className="font-bold mb-1">[DEVELOPMENT SIMULATION TOKEN]</p>
                    <p className="font-mono text-[11px] break-all bg-white p-2 rounded-lg border border-amber-300">
                      {result.reset_token}
                    </p>
                    <div className="mt-2 text-right">
                      <Link
                        to={`/reset-password?token=${encodeURIComponent(result.reset_token)}`}
                        className="font-bold underline text-[#174C35] hover:text-[#27834A]"
                      >
                        Click here to proceed to reset password &rarr;
                      </Link>
                    </div>
                  </div>
                )}

                <div className="pt-2 text-center">
                  <Link
                    to="/login"
                    className="text-xs font-semibold text-[#27834A] dark:text-[#A8CDB4] hover:underline"
                  >
                    Back to Sign In
                  </Link>
                </div>
              </div>
            ) : (
              <form onSubmit={handleSubmit} className="space-y-4">
                <Input
                  label="Registered Email Address"
                  type="email"
                  required
                  autoComplete="email"
                  placeholder="you@domain.com"
                  icon={Mail}
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                />

                <Button
                  type="submit"
                  size="lg"
                  className="w-full"
                  loading={submitting}
                >
                  {submitting ? 'Dispatching Token...' : 'Send Reset Link'}
                </Button>

                <div className="pt-3 text-center">
                  <Link
                    to="/login"
                    className="inline-flex items-center text-xs font-semibold text-[#718477] hover:text-[#174C35] hover:underline"
                  >
                    <ArrowLeft className="w-3.5 h-3.5 mr-1" />
                    <span>Return to Login</span>
                  </Link>
                </div>
              </form>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
