import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Route, Routes } from "react-router";
import { ApiError } from "./api";
import { AuthProvider } from "./auth";
import "./index.css";
import Layout from "./Layout";
import Assistant from "./pages/Assistant";
import Enquiry from "./pages/Enquiry";
import Facts from "./pages/Facts";
import Home from "./pages/Home";
import LeadPage from "./pages/LeadPage";
import Leads from "./pages/Leads";
import { LogIn, SignUp } from "./pages/LogIn";
import NotFound from "./pages/NotFound";
import Quality from "./pages/Quality";
import SettingsPage from "./pages/Settings";
import Today from "./pages/Today";

const queries = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 10_000,
      // Trying again helps with a lost connection, but not with "not found".
      retry: (count, error) => count < 2 && (!(error instanceof ApiError) || error.status === 0 || error.status >= 500),
    },
  },
});

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={queries}>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/login" element={<LogIn />} />
            <Route path="/signup" element={<SignUp />} />
            <Route path="/enquiry/:formKey" element={<Enquiry />} />
            <Route element={<Layout />}>
              <Route path="/today" element={<Today />} />
              <Route path="/leads" element={<Leads />} />
              <Route path="/leads/:id" element={<LeadPage />} />
              <Route path="/assistant" element={<Assistant />} />
              <Route path="/facts" element={<Facts />} />
              <Route path="/quality" element={<Quality />} />
              <Route path="/settings" element={<SettingsPage />} />
            </Route>
            <Route path="*" element={<NotFound />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  </StrictMode>,
);
