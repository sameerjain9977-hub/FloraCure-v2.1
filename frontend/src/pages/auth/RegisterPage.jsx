import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Sprout, Lock, Mail, User as UserIcon, AlertCircle } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { extractApiError } from '../../services/api';
import { Button } from '../../components/ui/Button';
import { Input } from '../../components/ui/Input';
import { Card, CardContent } from '../../components/ui/Card';

export default function RegisterPage() {
  const navigate = useNavigate();
  const { register } = useAuth();

  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (password !== confirmPassword) {
      setError('Passwords do not match.');
      return;
    }

    setSubmitting(true);
    try {
      await register(email, password, fullName);
      navigate('/', { replace: true });
    } catch (err) {
      setError(extractApiError(err, 'Registration failed. Please check your details.'));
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
            Create your account
          </h2>
          <p className="text-xs text-[#718477] dark:text-sage-300 mt-1">
            Join the botanical intelligence, plant health, and herb garden platform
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
                label="Full Name"
                type="text"
                required
                autoComplete="name"
                placeholder="Ayush Sharma"
                icon={UserIcon}
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
              />

              <Input
                label="Email Address"
                type="email"
                required
                autoComplete="email"
                placeholder="ayush@domain.com"
                icon={Mail}
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />

              <Input
                label="Password"
                type="password"
                required
                autoComplete="new-password"
                placeholder="At least 8 chars with upper, lower, digit"
                icon={Lock}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                helperText="Must be 8+ characters with uppercase, lowercase, and a number."
              />

              <Input
                label="Confirm Password"
                type="password"
                required
                autoComplete="new-password"
                placeholder="Re-enter password"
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
                {submitting ? 'Creating Account...' : 'Register'}
              </Button>
            </form>

            <div className="mt-6 pt-5 border-t border-[#174C35]/10 dark:border-botanical-800 text-center text-xs text-[#718477] dark:text-sage-300">
              Already have an account?{' '}
              <Link
                to="/login"
                className="font-semibold text-[#27834A] dark:text-[#A8CDB4] hover:underline"
              >
                Sign in here
              </Link>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
