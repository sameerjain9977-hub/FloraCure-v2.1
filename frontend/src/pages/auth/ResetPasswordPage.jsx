import React, { useState } from 'react';
import { Link, useSearchParams, useNavigate } from 'react-router-dom';
import { Sprout, Lock, AlertCircle, CheckCircle, ArrowLeft } from 'lucide-react';
import { resetPassword } from '../../services/auth';
import { Button } from '../../components/ui/Button';
import { Input } from '../../components/ui/Input';
import { Card, CardContent } from '../../components/ui/Card';

export default function ResetPasswordPage() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();

  const [token, setToken] = useState(searchParams.get('token') || '');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [success, setSuccess] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (newPassword !== confirmPassword) {
      setError('Passwords do not match.');
      return;
    }

    setSubmitting(true);
    try {
      await resetPassword(token, newPassword);
      setSuccess(true);
      setTimeout(() => {
        navigate('/login');
      }, 3000);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to reset password. Token may be expired or invalid.');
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
            Set new password
          </h2>
          <p className="text-xs text-[#718477] dark:text-sage-300 mt-1">
            Provide your verified token and choose a strong new password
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

            {success ? (
              <div className="text-center space-y-4">
                <div className="w-12 h-12 rounded-full bg-[#EDF5EF] text-[#27834A] flex items-center justify-center mx-auto">
                  <CheckCircle className="w-6 h-6" />
                </div>
                <h3 className="text-base font-bold text-[#193529] dark:text-white">
                  Password Updated Successfully
                </h3>
                <p className="text-xs text-[#718477] dark:text-sage-300 leading-relaxed">
                  Your password has been securely updated with Argon2id hashing. Redirecting to login...
                </p>
                <div className="pt-2">
                  <Button size="sm" onClick={() => navigate('/login')}>
                    Sign In Now
                  </Button>
                </div>
              </div>
            ) : (
              <form onSubmit={handleSubmit} className="space-y-4">
                <Input
                  label="Password Reset Token"
                  type="text"
                  required
                  placeholder="Paste reset token"
                  value={token}
                  onChange={(e) => setToken(e.target.value)}
                  helperText="Single-use token valid for 15 minutes."
                />

                <Input
                  label="New Password"
                  type="password"
                  required
                  placeholder="At least 8 chars with upper, lower, digit"
                  icon={Lock}
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                />

                <Input
                  label="Confirm New Password"
                  type="password"
                  required
                  placeholder="Re-enter new password"
                  icon={Lock}
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                />

                <Button
                  type="submit"
                  size="lg"
                  className="w-full mt-2"
                  loading={submitting}
                >
                  {submitting ? 'Updating Password...' : 'Save New Password'}
                </Button>

                <div className="pt-3 text-center">
                  <Link
                    to="/login"
                    className="inline-flex items-center text-xs font-semibold text-[#718477] hover:text-[#174C35] hover:underline"
                  >
                    <ArrowLeft className="w-3.5 h-3.5 mr-1" />
                    <span>Back to Sign In</span>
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
