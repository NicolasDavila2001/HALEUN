import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { GuestOnlyRoute, ProtectedRoute } from './components/ProtectedRoute';
import { AuthProvider } from './context/AuthContext';
import { I18nProvider } from './context/I18nContext';
import AppLayout from './components/AppLayout';
import Categorias from './pages/Categorias';
import Conversacion from './pages/Conversacion';
import Examen from './pages/Examen';
import Home from './pages/Home';
import Lecciones from './pages/Lecciones';
import Login from './pages/Login';
import Modelos from './pages/Modelos';
import Register from './pages/Register';
import Onboarding from './pages/Onboarding';
import SpeechService from './pages/SpeechService';
import AdminManagement from './pages/AdminManagement';
function App() {
  return (
    <I18nProvider>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<Login />} />
            <Route path="/registro" element={<Register />} />
            <Route element={<AppLayout />}>
              <Route path="/inicio" element={<Home />} />
              <Route path="/lecciones" element={<Lecciones />} />
              <Route path="/modelos" element={<Modelos />} />
              <Route path="/categorias" element={<Categorias />} />
              <Route path="/conversacion" element={<Conversacion />} />
              <Route path="/examen" element={<Examen />} />
              <Route path="/onboarding" element={<Onboarding />} />
              <Route path="/administracion/:section" element={<ProtectedRoute allowedRoles={['administrator']} requireOnboarded={false}><AdminManagement /></ProtectedRoute>} />
              <Route
                path="/administracion/speech"
                element={(
                  <ProtectedRoute allowedRoles={['administrator']} requireOnboarded={false}>
                    <SpeechService />
                  </ProtectedRoute>
                )}
              />
            </Route>
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </I18nProvider>
  );
}

export default App;
