import { lazy, Suspense } from "react";
import { Navigate, Route, Routes } from "react-router-dom";

import LoadingScreen from "./components/LoadingScreen.jsx";
import ProtectedRoute from "./components/ProtectedRoute.jsx";
import MainLayout from "./layouts/MainLayout.jsx";
import Account from "./pages/Account.jsx";
import Budgets from "./pages/Budgets.jsx";
import Chat from "./pages/Chat.jsx";
import Goals from "./pages/Goals.jsx";
import Loans from "./pages/Loans.jsx";
import Planner from "./pages/Planner.jsx";
import Transactions from "./pages/Transactions.jsx";

const Dashboard = lazy(() => import("./pages/Dashboard.jsx"));

export default function App() {
  return (
    <Routes>
      <Route
        element={
          <ProtectedRoute>
            <MainLayout />
          </ProtectedRoute>
        }
      >
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="account" element={<Account />} />
        <Route
          path="dashboard"
          element={
            <Suspense fallback={<LoadingScreen label="Loading dashboard…" />}>
              <Dashboard />
            </Suspense>
          }
        />
        <Route path="transactions" element={<Transactions />} />
        <Route path="budgets" element={<Budgets />} />
        <Route path="goals" element={<Goals />} />
        <Route path="loans" element={<Loans />} />
        <Route path="planner" element={<Planner />} />
        <Route path="chat" element={<Chat />} />
        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Route>
    </Routes>
  );
}
