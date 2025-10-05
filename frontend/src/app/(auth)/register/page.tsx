'use client';

import React, { useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { useToast } from '@/components/ui/use-toast';
import { useRegister } from '@/hooks/useApi';
import { SanitizedInput } from '@/components/common/SanitizedInputs';

export default function RegisterPage() {
  const router = useRouter();
  const { toast } = useToast();
  const registerMutation = useRegister();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [name, setName] = useState('');

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await registerMutation.mutateAsync({ email, password, full_name: name });
      toast({ title: 'Account created', description: 'You can now sign in.' });
      router.push('/login');
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'Please try again';
      toast({ title: 'Registration failed', description: message, variant: 'destructive' });
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-background px-4">
      <Card className="w-full max-w-md glass-card">
        <CardHeader className="space-y-1">
          <CardTitle className="text-2xl font-bold text-center">Create account</CardTitle>
          <CardDescription className="text-center">Join the SEO Toolkit</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={onSubmit} className="space-y-4">
            <SanitizedInput
              id="name"
              label="Full name"
              type="name"
              value={name}
              onChange={setName}
              required
              className="glass-button"
            />
            <SanitizedInput
              id="email"
              label="Email"
              type="email"
              value={email}
              onChange={setEmail}
              required
              className="glass-button"
            />
            <SanitizedInput
              id="password"
              label="Password"
              type="password"
              value={password}
              onChange={setPassword}
              required
              className="glass-button"
            />
            <Button type="submit" variant="primary" className="w-full" disabled={registerMutation.isPending}>
              {registerMutation.isPending ? 'Creating...' : 'Create account'}
            </Button>
          </form>
          <div className="mt-4 text-center text-sm">
            Already have an account?{' '}
            <Link href="/login" className="text-primary hover:underline">
              Sign in
            </Link>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
