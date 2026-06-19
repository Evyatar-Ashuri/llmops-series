import { createBrowserRouter, Navigate } from "react-router-dom";
import { ProtectedLayout } from "../components/layout/ProtectedLayout";
import { PublicLayout } from "../components/layout/PublicLayout";
import { LoginPage } from "../pages/LoginPage";
import { NotFoundPage } from "../pages/NotFoundPage";
import { RoutePlaceholder } from "./RoutePlaceholder";

export const router = createBrowserRouter([
  {
    element: <PublicLayout />,
    children: [
      {
        path: "/login",
        element: <LoginPage />,
      },
    ],
  },
  {
    element: <ProtectedLayout />,
    children: [
      {
        index: true,
        element: <Navigate to="/chat" replace />,
      },
      {
        path: "/chat",
        element: <RoutePlaceholder label="Chat workspace" />,
      },
      {
        path: "/chat/:sessionId",
        element: <RoutePlaceholder label="Chat session" />,
      },
      {
        path: "/settings",
        element: <RoutePlaceholder label="Settings" />,
      },
    ],
  },
  {
    path: "*",
    element: <NotFoundPage />,
  },
]);
