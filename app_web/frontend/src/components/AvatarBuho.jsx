import { useEffect, useState } from 'react';
import buhoNormal from '../assets/Avatar/Nacho_Normal.png';
import buhoHablando from '../assets/Avatar/Nacho_hablando.png';
import buhoParpadeo from '../assets/Avatar/Nacho_ojocerrado.png';

export default function AvatarBuho({
  estaGenerandoTexto = false,
  estaEscuchandoUsuario = false,
  className = '',
}) {
  const [estaParpadeando, setEstaParpadeando] = useState(false);
  const [bocaAbierta, setBocaAbierta] = useState(false);

  useEffect(() => {
    if (estaGenerandoTexto || estaEscuchandoUsuario) {
      setEstaParpadeando(false);
      return undefined;
    }

    let timeoutId;
    const intervalId = setInterval(() => {
      setEstaParpadeando(true);
      timeoutId = setTimeout(() => setEstaParpadeando(false), 150);
    }, 3500);

    return () => {
      clearInterval(intervalId);
      clearTimeout(timeoutId);
    };
  }, [estaGenerandoTexto, estaEscuchandoUsuario]);

  useEffect(() => {
    if (!estaGenerandoTexto) {
      setBocaAbierta(false);
      return undefined;
    }

    setBocaAbierta(false);
    const intervalId = setInterval(() => {
      setBocaAbierta((previous) => !previous);
    }, 140);

    return () => clearInterval(intervalId);
  }, [estaGenerandoTexto]);

  const imagenActual = estaGenerandoTexto
    ? bocaAbierta ? buhoHablando : buhoNormal
    : !estaEscuchandoUsuario && estaParpadeando
      ? buhoParpadeo
      : buhoNormal;

  return (
    <div className={`flex items-center justify-center ${className}`}>
      <div
        className="h-full w-full transition-transform duration-200"
        style={{
          transform: estaGenerandoTexto && bocaAbierta
            ? 'translateY(-4px) scale(1.02)'
            : 'translateY(0) scale(1)',
        }}
      >
        <img
          src={imagenActual}
          alt={estaGenerandoTexto ? 'Nacho está respondiendo' : 'Nacho está escuchando'}
          className="h-full w-full object-contain drop-shadow-md"
        />
      </div>
    </div>
  );
}
