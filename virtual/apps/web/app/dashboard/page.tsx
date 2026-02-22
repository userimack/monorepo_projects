'use client';

import { useEffect, useState } from 'react';
import { useAuthStore } from '@/store/auth';
import { useMarketStore } from '@/store/market';
import { portfolioApi, vmeApi, tradingApi } from '@/lib/api';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { formatCurrency, formatPercentage } from '@/lib/utils';
import { TrendingUp, TrendingDown, Wallet, Activity, BarChart3 } from 'lucide-react';

export default function DashboardPage() {
  const user = useAuthStore((state) => state.user);
  const connect = useMarketStore((state) => state.connect);
  const [balance, setBalance] = useState<any>(null);
  const [portfolio, setPortfolio] = useState<any>(null);
  const [positions, setPositions] = useState<any[]>([]);
  const [orders, setOrders] = useState<any[]>([]);

  useEffect(() => {
    const token = localStorage.getItem('accessToken');
    if (token) {
      connect(token);
    }

    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [balanceRes, portfolioRes, positionsRes, ordersRes] = await Promise.all([
        vmeApi.getBalance(),
        portfolioApi.getSummary(),
        tradingApi.getPositions(),
        tradingApi.getOrders(),
      ]);

      setBalance(balanceRes.data.data);
      setPortfolio(portfolioRes.data.data);
      setPositions(positionsRes.data.data);
      setOrders(ordersRes.data.data.slice(0, 5));
    } catch (error) {
      console.error('Failed to fetch data:', error);
    }
  };

  if (!balance || !portfolio) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-lg">Loading...</div>
      </div>
    );
  }

  const totalPnl = parseFloat(portfolio.totalPnl);
  const dayPnl = parseFloat(portfolio.dayPnl);

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white border-b">
        <div className="max-w-7xl mx-auto px-4 py-4 flex justify-between items-center">
          <h1 className="text-2xl font-bold text-gray-900">TradeMock India</h1>
          <div className="flex items-center gap-4">
            <span className="text-sm text-gray-600">
              {user?.displayName} ({user?.tier})
            </span>
            <Button variant="outline" size="sm">Logout</Button>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 py-6 space-y-6">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-gray-600">
                Available Cash
              </CardTitle>
              <Wallet className="h-4 w-4 text-gray-400" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">
                {formatCurrency(balance.availableCash)}
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-gray-600">
                Total P&L
              </CardTitle>
              {totalPnl >= 0 ? (
                <TrendingUp className="h-4 w-4 text-green-500" />
              ) : (
                <TrendingDown className="h-4 w-4 text-red-500" />
              )}
            </CardHeader>
            <CardContent>
              <div className={`text-2xl font-bold ${totalPnl >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                {formatCurrency(totalPnl)}
              </div>
              <p className="text-xs text-gray-500 mt-1">
                {formatPercentage(portfolio.totalPnlPercent)}
              </p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-gray-600">
                Day P&L
              </CardTitle>
              <Activity className="h-4 w-4 text-gray-400" />
            </CardHeader>
            <CardContent>
              <div className={`text-2xl font-bold ${dayPnl >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                {formatCurrency(dayPnl)}
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-gray-600">
                Portfolio Value
              </CardTitle>
              <BarChart3 className="h-4 w-4 text-gray-400" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">
                {formatCurrency(portfolio.currentValue)}
              </div>
            </CardContent>
          </Card>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <Card>
            <CardHeader>
              <CardTitle>Open Positions</CardTitle>
            </CardHeader>
            <CardContent>
              {positions.length === 0 ? (
                <p className="text-sm text-gray-500">No open positions</p>
              ) : (
                <div className="space-y-3">
                  {positions.map((position) => {
                    const pnl = parseFloat(position.pnl);
                    return (
                      <div
                        key={position.id}
                        className="flex justify-between items-center p-3 bg-gray-50 rounded-lg"
                      >
                        <div>
                          <p className="font-medium">{position.symbol}</p>
                          <p className="text-sm text-gray-500">
                            {position.quantity} @ {formatCurrency(position.averagePrice)}
                          </p>
                        </div>
                        <div className="text-right">
                          <p className={`font-medium ${pnl >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                            {formatCurrency(pnl)}
                          </p>
                          <p className="text-sm text-gray-500">{position.side}</p>
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Recent Orders</CardTitle>
            </CardHeader>
            <CardContent>
              {orders.length === 0 ? (
                <p className="text-sm text-gray-500">No recent orders</p>
              ) : (
                <div className="space-y-3">
                  {orders.map((order) => (
                    <div
                      key={order.id}
                      className="flex justify-between items-center p-3 bg-gray-50 rounded-lg"
                    >
                      <div>
                        <p className="font-medium">{order.symbol}</p>
                        <p className="text-sm text-gray-500">
                          {order.side} {order.quantity} @ {order.orderType}
                        </p>
                      </div>
                      <div className="text-right">
                        <span
                          className={`text-xs px-2 py-1 rounded-full ${
                            order.status === 'FILLED'
                              ? 'bg-green-100 text-green-700'
                              : order.status === 'PENDING'
                              ? 'bg-yellow-100 text-yellow-700'
                              : 'bg-gray-100 text-gray-700'
                          }`}
                        >
                          {order.status}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </main>
    </div>
  );
}
