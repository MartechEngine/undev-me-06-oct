import React, { useMemo } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { CreditCard, Coins, History, Download, Plus, ExternalLink } from "lucide-react";
import { useCreditBalance, useCreditLedger, useCreditPacks, useCreatePaymentOrder, usePaymentGateways } from "@/hooks/useApi";
import { useToast } from "@/components/ui/use-toast";
import type { AxiosResponse } from 'axios';
import type { PaymentOrderOut } from '@/lib/api';
import { useDashboardEvents } from '@/lib/sse';
import { useRouteParams } from '@/lib/useRouteParams';
import { useQueryClient } from '@tanstack/react-query';

const BillingCreditsSettings = () => {
  const { toast } = useToast();
  const { projectId } = useRouteParams<{ projectId: string }>();
  const queryClient = useQueryClient();
  const { data: balanceResp } = useCreditBalance();
  const { data: ledgerResp } = useCreditLedger(0, 10);
  const { data: packs } = useCreditPacks(true);
  const gateways = usePaymentGateways();
  const createOrder = useCreatePaymentOrder();

  const creditBalance = Number(balanceResp?.balance ?? 0);
  const transactions = useMemo(() => {
    return (ledgerResp || []).map((e) => {
      const isPurchase = String(e.transaction_type).startsWith('purchase');
      const isRefund = String(e.transaction_type).startsWith('refund');
      const type = isPurchase ? 'Purchase' : (isRefund ? 'Refund' : 'Usage');
      const amountSigned = e.amount;
      const amount = `${amountSigned >= 0 ? '+' : ''}${amountSigned}`;
      return {
        id: e.id,
        date: new Date(e.created_at).toISOString().slice(0, 10),
        type,
        amount,
        cost: '',
        status: isPurchase ? 'Completed' : (isRefund ? 'Refunded' : 'Used'),
      };
    });
  }, [ledgerResp]);

  const exportCsv = () => {
    try {
      const rows = [
        ['id', 'date', 'type', 'amount', 'status'],
        ...transactions.map(t => [t.id, t.date, t.type, t.amount, t.status])
      ];
      const csv = rows.map(r => r.map(v => `"${String(v).replace(/"/g, '""')}"`).join(',')).join('\n');
      const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `transactions_${new Date().toISOString().slice(0,10)}.csv`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      toast({ title: 'Exported', description: 'Transaction CSV downloaded.' });
    } catch (e: unknown) {
      toast({ title: 'Export failed', description: e instanceof Error ? e.message : String(e), variant: 'destructive' });
    }
  };

  // Refresh credits data on SSE budget/credit events (top-level hook)
  useDashboardEvents(String(projectId || ''), {
    withCredentials: true,
    onMessage: (evt) => {
      const type = String(evt.event || '').toUpperCase();
      if (type === 'BUDGET_UPDATED' || type === 'BALANCE_UPDATED' || type === 'CREDIT_CONSUMED' || type === 'CREDIT_RESERVED' || type === 'CREDIT_REFUNDED') {
        queryClient.invalidateQueries({ queryKey: ['credits'] });
      }
    },
  });

  const handlePurchase = async (packId: number) => {
    try {
      const res = await createOrder.mutateAsync({ credit_pack_id: packId, gateway: 'razorpay' }) as AxiosResponse<PaymentOrderOut>;
      const url = res.data?.gateway_payment_url ?? undefined;
      if (url) {
        window.open(url, '_blank', 'noopener,noreferrer');
      }
      toast({ title: 'Order created', description: 'Payment initiated. Your credits will update on completion.' });
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : String(e);
      toast({ title: 'Purchase failed', description: msg, variant: 'destructive' });
    }
  };

  return (
    <div className="space-y-6">
      {/* Credit Balance */}
      <Card className="glass-card">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Coins size={18} className="text-primary" />
            Credit Balance
          </CardTitle>
          <CardDescription>
            Your current credits and usage overview
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          <div className="text-center py-6">
            <div className="text-4xl font-bold text-gradient mb-2" aria-label={`${creditBalance.toLocaleString()} available credits`}>{creditBalance.toLocaleString()}</div>
            <p className="text-muted-foreground">Available Credits</p>
            <Badge className="mt-2 bg-primary/20 text-primary border-primary/50" aria-label="Welcome bonus information">
              Welcome bonus: +500 credits added after email verification
            </Badge>
          </div>
          
          <div className="space-y-3">
            <div className="flex justify-between text-sm">
              <span>Credits used this month</span>
              <span className="text-muted-foreground">750 / 2000</span>
            </div>
            <Progress value={37.5} className="h-2" aria-label="Credits usage: 37.5% used this month" aria-valuemin={0} aria-valuemax={100} aria-valuenow={37.5} />
          </div>
          
          <div className="grid grid-cols-3 gap-4 pt-4">
            <div className="text-center p-3 rounded-lg glass-button bg-background/30">
              <div className="text-lg font-semibold text-primary">125</div>
              <div className="text-xs text-muted-foreground">This Week</div>
            </div>
            <div className="text-center p-3 rounded-lg glass-button bg-background/30">
              <div className="text-lg font-semibold text-primary">750</div>
              <div className="text-xs text-muted-foreground">This Month</div>
            </div>
            <div className="text-center p-3 rounded-lg glass-button bg-background/30">
              <div className="text-lg font-semibold text-primary">2,340</div>
              <div className="text-xs text-muted-foreground">All Time</div>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Purchase Credits */}
      <Card className="glass-card">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <CreditCard size={18} className="text-primary" />
            Purchase Credits
          </CardTitle>
          <CardDescription>
            Add credits to your account with our pay-as-you-go model
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {(packs || []).filter(p => p.is_active).map((pack) => {
              const priceUsd = (pack.price_subunits || 0) / 100;
              const totalCredits = pack.credits_awarded + Math.round(pack.credits_awarded * (pack.bonus_percentage || 0));
              return (
                <div key={pack.id} className={`relative p-4 rounded-lg glass-button bg-background/30`}>
                  <div className="text-center space-y-3">
                    <div className="text-2xl font-bold text-primary">{totalCredits.toLocaleString()}</div>
                    <div className="text-xs text-muted-foreground">Credits (incl. bonus)</div>
                    <div className="text-xl font-semibold">${priceUsd.toFixed(2)} {pack.currency}</div>
                    <Button 
                      className={`w-full btn-primary`} 
                      disabled={createOrder.isPending} 
                      onClick={() => handlePurchase(Number(pack.id))}
                      aria-label={`Purchase ${totalCredits.toLocaleString()} credits for ${priceUsd.toFixed(2)} ${pack.currency}`}
                    >
                      <Plus size={14} className="mr-1" />
                      {createOrder.isPending ? 'Processing...' : 'Purchase'}
                    </Button>
                  </div>
                </div>
              );
            })}
          </div>
          <div className="p-3 rounded-lg bg-background/20 mt-4">
            <p className="text-xs text-muted-foreground text-center">
              Powered by {((gateways.data?.available_gateways || [])[0] || 'Razorpay')} • Secure payment processing • No subscriptions
            </p>
          </div>
        </CardContent>
      </Card>

      {/* Transaction History */}
      <Card className="glass-card">
        <CardHeader>
          <CardTitle className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <History size={18} className="text-primary" />
              Transaction History
            </div>
            <Button variant="outline" size="sm" className="glass-button" onClick={exportCsv}>
              <Download size={14} className="mr-1" />
              Export
            </Button>
          </CardTitle>
          <CardDescription>
            View your recent credit transactions and usage
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-3">
            {transactions.map((transaction) => (
              <div key={transaction.id} className="flex items-center justify-between p-3 rounded-lg glass-button">
                <div className="flex items-center gap-3">
                  <div className={`w-2 h-2 rounded-full ${
                    transaction.type === 'Purchase' ? 'bg-primary' : 'bg-muted-foreground'
                  }`} />
                  <div>
                    <div className="font-medium text-sm">{transaction.type}</div>
                    <div className="text-xs text-muted-foreground">{transaction.date}</div>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <div className="text-right">
                    <div className={`font-medium text-sm ${
                      transaction.amount.startsWith('+') ? 'text-primary' : 'text-muted-foreground'
                    }`}>
                      {transaction.amount}
                    </div>
                    {transaction.cost && (
                      <div className="text-xs text-muted-foreground">{transaction.cost}</div>
                    )}
                  </div>
                  <Badge variant="outline" className="text-xs border-blue-500/50 text-blue-400 bg-blue-500/10">
                    {transaction.status}
                  </Badge>
                </div>
              </div>
            ))}
          </div>
          <Button variant="ghost" className="w-full mt-4 glass-button" aria-label="View all transaction history">
            <ExternalLink size={14} className="mr-1" />
            View All Transactions
          </Button>
        </CardContent>
      </Card>
    </div>
  );
};

export default BillingCreditsSettings;