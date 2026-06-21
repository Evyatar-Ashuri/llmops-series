import { createBrowserRouter, Navigate } from "react-router-dom";
import { ProtectedLayout } from "../components/layout/ProtectedLayout";
import { PublicLayout } from "../components/layout/PublicLayout";
import { LoginPage } from "../pages/LoginPage";
import { NotFoundPage } from "../pages/NotFoundPage";
import { ChatPage } from "../pages/ChatPage";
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
        element: <ChatPage />,
      },
      {
        path: "/chat/:sessionId",
        element: <ChatPage />,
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
