'use client';

import { useState } from 'react';
import { CreditCard, Download, History } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
// import { useParams } from 'next/navigation';

// Mock data - will be replaced with API calls
const mockCreditPacks = [
  { id: 1, name: 'Starter Pack', credits: 500, price: 29, bonus: 0 },
  { id: 2, name: 'Professional Pack', credits: 1500, price: 79, bonus: 10 },
  { id: 3, name: 'Enterprise Pack', credits: 5000, price: 199, bonus: 20 },
];

const mockLedgerEntries = [
  { id: 1, date: '2024-01-15', type: 'purchase', amount: 500, description: 'Starter Pack purchase', balance: 1250 },
  { id: 2, date: '2024-01-14', type: 'consumption', amount: -25, description: 'Technical SEO scan', balance: 750 },
  { id: 3, date: '2024-01-13', type: 'consumption', amount: -50, description: 'Full site audit', balance: 775 },
  { id: 4, date: '2024-01-12', type: 'purchase', amount: 1500, description: 'Professional Pack purchase', balance: 825 },
];

export default function BillingPage() {
  const [selectedPack, setSelectedPack] = useState<number | null>(null);
  const [isProcessing, setIsProcessing] = useState(false);

  const handlePurchase = async (packId: number) => {
    setIsProcessing(true);
    try {
      // TODO: Implement payment order creation
      // const response = await api.payments.createOrder({ credit_pack_id: packId });
      console.log('Creating order for pack:', packId);
      
      // Mock success
      setTimeout(() => {
        setIsProcessing(false);
        setSelectedPack(null);
      }, 2000);
    } catch (error) {
      console.error('Payment failed:', error);
      setIsProcessing(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Billing & Credits</h1>
        <p className="text-muted-foreground">
          Manage your credit balance and purchase additional credits
        </p>
      </div>

      {/* Current Balance */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center space-x-2">
            <CreditCard className="h-5 w-5" />
            <span>Current Balance</span>
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex items-center justify-between">
            <div>
              <div className="text-3xl font-bold">1,250</div>
              <p className="text-sm text-muted-foreground">Credits available</p>
            </div>
            <Badge variant="secondary" className="text-sm">
              Good standing
            </Badge>
          </div>
        </CardContent>
      </Card>

      {/* Credit Packs */}
      <Card>
        <CardHeader>
          <CardTitle>Purchase Credits</CardTitle>
          <CardDescription>
            Choose a credit pack to continue using SEO Toolkit features
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid gap-4 md:grid-cols-3">
            {mockCreditPacks.map((pack) => (
              <div
                key={pack.id}
                className={`p-4 rounded-lg border cursor-pointer transition-colors ${
                  selectedPack === pack.id ? 'border-primary bg-primary/5' : 'border-border hover:border-primary/50'
                }`}
                onClick={() => setSelectedPack(pack.id)}
              >
                <div className="text-center space-y-2">
                  <h3 className="font-semibold">{pack.name}</h3>
                  <div className="text-2xl font-bold">${pack.price}</div>
                  <div className="text-sm text-muted-foreground">
                    {pack.credits.toLocaleString()} credits
                    {pack.bonus > 0 && (
                      <Badge variant="secondary" className="ml-2">
                        +{pack.bonus}% bonus
                      </Badge>
                    )}
                  </div>
                  <Button 
                    className="w-full" 
                    variant={selectedPack === pack.id ? 'default' : 'outline'}
                    onClick={(e) => {
                      e.stopPropagation();
                      handlePurchase(pack.id);
                    }}
                    disabled={isProcessing}
                  >
                    {isProcessing && selectedPack === pack.id ? 'Processing...' : 'Purchase'}
                  </Button>
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Transaction History */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <div>
            <CardTitle className="flex items-center space-x-2">
              <History className="h-5 w-5" />
              <span>Transaction History</span>
            </CardTitle>
            <CardDescription>
              Your recent credit transactions and usage
            </CardDescription>
          </div>
          <Button variant="outline" size="sm">
            <Download className="h-4 w-4 mr-2" />
            Export
          </Button>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Date</TableHead>
                <TableHead>Type</TableHead>
                <TableHead>Description</TableHead>
                <TableHead className="text-right">Amount</TableHead>
                <TableHead className="text-right">Balance</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {mockLedgerEntries.map((entry) => (
                <TableRow key={entry.id}>
                  <TableCell className="font-medium">
                    {new Date(entry.date).toLocaleDateString()}
                  </TableCell>
                  <TableCell>
                    <Badge variant={entry.type === 'purchase' ? 'default' : 'secondary'}>
                      {entry.type}
                    </Badge>
                  </TableCell>
                  <TableCell>{entry.description}</TableCell>
                  <TableCell className={`text-right font-medium ${
                    entry.amount > 0 ? 'text-green-600' : 'text-red-600'
                  }`}>
                    {entry.amount > 0 ? '+' : ''}{entry.amount}
                  </TableCell>
                  <TableCell className="text-right font-medium">
                    {entry.balance.toLocaleString()}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </div>
  );
}
