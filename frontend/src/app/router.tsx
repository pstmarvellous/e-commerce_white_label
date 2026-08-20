import React from "react";
import { Routes, Route } from "react-router-dom";

export const AppRouter: React.FC = () => {
  return (
    <Routes>
      <Route
        path="/"
        element={
          <div className="flex flex-col items-center justify-center min-h-screen px-4">
            <div className="max-w-md w-full bg-white shadow-lg rounded-xl p-8 text-center border border-gray-100">
              <h1 className="text-3xl font-bold text-gray-900 mb-2">CommerceForge</h1>
              <p className="text-gray-600 mb-6">
                Reusable Single-Vendor E-Commerce Platform Foundation
              </p>
              <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-green-50 text-green-700 text-sm font-medium">
                <span className="w-2 h-2 rounded-full bg-green-500 animate-pulse"></span>
                Phase 0 Foundation Ready
              </div>
            </div>
          </div>
        }
      />
    </Routes>
  );
};
