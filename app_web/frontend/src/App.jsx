import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { GuestOnlyRoute, ProtectedRoute } from './components/ProtectedRoute';
import { AuthProvider } from './context/AuthContext';
import { I18nProvider } from './context/I18nContext';
import Conversacion from './pages/Conversacion';
import Examen from './pages/Examen';
import Home from './pages/Home';
import Lecciones from './pages/Lecciones';
import Login from './pages/Login';
import Modelos from './pages/Modelos';
import Onboarding from './pages/Onboarding';
import Register from './pages/Register';

function App() {
  return (
    <I18nProvider>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route
              path="/"
              element={
                <GuestOnlyRoute>
                  <Login />
                </GuestOnlyRoute>
              }
            />
            <Route
              path="/registro"
              element={
                <GuestOnlyRoute>
                  <Register />
                </GuestOnlyRoute>
              }
            />
            <Route
              path="/onboarding"
              element={
                <ProtectedRoute allowedRoles={['learner']} requireOnboarded={false}>
                  <Onboarding />
                </ProtectedRoute>
              }
            />
            <Route
              path="/inicio"
              element={
                <ProtectedRoute>
                  <Home />
                </ProtectedRoute>
              }
            />
            <Route
              path="/lecciones"
              element={
                <ProtectedRoute>
                  <Lecciones />
                </ProtectedRoute>
              }
            />
            <Route
              path="/modelos"
              element={
                <ProtectedRoute>
                  <Modelos />
                </ProtectedRoute>
              }
            />
            <Route
              path="/conversacion"
              element={
                <ProtectedRoute>
                  <Conversacion />
                </ProtectedRoute>
              }
            />
            <Route
              path="/examen"
              element={
                <ProtectedRoute requireOnboarded={false}>
                  <Examen />
                </ProtectedRoute>
              }
            />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </I18nProvider>
  );
}

export default App;
