import { useNavigate } from 'react-router-dom';
import NachoLecc from '../assets/Nacho_Lecc.png';
export default function NombreComponente() {
  const navigate = useNavigate();

  return (
    <>
            <div className="relative flex min-h-0 flex-1 w-full flex-col bg-background">
                {/* ================= HALEUN UI HEADER (Idéntico a Menú Principal) ================= */}

                <div className="flex w-full shrink-0 items-center justify-between px-4 py-2 sm:px-8">
                    <button type="button" onClick={() => navigate('/modelos', { state: { returnTo: '/conversacion' } })} className="inline-flex h-10 items-center justify-center gap-2 rounded-xl bg-primary px-4 text-sm font-bold text-white shadow-sm transition hover:bg-primary-container">

                    <span className="material-symbols-outlined text-[18px]">arrow_back</span>
                    Volver a modelos

                    </button>
                    <button type="button" onClick={() => navigate('/inicio')} className="inline-flex h-10 items-center justify-center gap-2 rounded-xl border border-slate-300 bg-white px-4 text-sm font-bold text-primary shadow-sm transition hover:bg-slate-50" >
                    <span className="material-symbols-outlined text-[18px]">arrow_forward</span>
                        Inicio
                    </button>
                </div>

                {/* Subheader / Utility Filter Bar */}
                <div className="w-full bg-white/60 border-b border-slate-200/70 px-4 sm:px-8 py-3.5 flex flex-col md:flex-row md:items-center justify-between gap-3">
                <div>
                    <h2 className="font-display font-bold text-xl sm:text-2xl text-[#0d3b66]">
                    Selecciona una lección
                    </h2>
                    <p className="text-xs text-slate-500">
                    Elige la unidad temática que deseas practicar
                    </p>
                </div>
                {/* Interactive Skill Category Pills */}
                <div
                    className="flex max-w-full flex-wrap items-center gap-1 bg-slate-100 p-1 rounded-xl w-fit border border-slate-200/80"
                    id="categoryFilter"
                >
                    <button
                    className="filter-btn active-tab px-3.5 py-1.5 rounded-lg text-xs font-semibold text-white bg-[#176c3f] shadow-xs transition-all flex items-center gap-1.5"
                    data-cat="all"
                    onclick="setFilter('all')"
                    >
                    <span className="material-symbols-outlined text-[15px]">
                        auto_stories
                    </span>
                    Todos
                    </button>
                    <button
                    className="filter-btn px-3.5 py-1.5 rounded-lg text-xs font-semibold text-slate-600 hover:text-[#0d3b66] hover:bg-white/70 transition-all flex items-center gap-1.5"
                    data-cat="lectura"
                    onclick="setFilter('lectura')"
                    >
                    <span className="material-symbols-outlined text-[15px]">
                        menu_book
                    </span>
                    Lectura
                    </button>
                    <button
                    className="filter-btn px-3.5 py-1.5 rounded-lg text-xs font-semibold text-slate-600 hover:text-[#0d3b66] hover:bg-white/70 transition-all flex items-center gap-1.5"
                    data-cat="vocabulario"
                    onclick="setFilter('vocabulario')"
                    >
                    <span className="material-symbols-outlined text-[15px]">
                        spellcheck
                    </span>
                    Vocabulario
                    </button>
                    <button
                    className="filter-btn px-3.5 py-1.5 rounded-lg text-xs font-semibold text-slate-600 hover:text-[#0d3b66] hover:bg-white/70 transition-all flex items-center gap-1.5"
                    data-cat="gramatica"
                    onclick="setFilter('gramatica')"
                    >
                    <span className="material-symbols-outlined text-[15px]">
                        rule
                    </span>
                    Gramática
                    </button>
                    <button
                    className="filter-btn px-3.5 py-1.5 rounded-lg text-xs font-semibold text-slate-600 hover:text-[#0d3b66] hover:bg-white/70 transition-all flex items-center gap-1.5 cursor-pointer"
                    data-cat="unidad"
                    type="button"
                    >
                    <span className="material-symbols-outlined text-[15px]">
                        folder
                    </span>
                    Unidad
                    </button>
                </div>
                </div>
                {/* Lessons Gallery Grid (Simplified Cards) */}
                <div className="w-full min-h-0 flex-1 px-4 sm:px-8 py-5 overflow-y-auto">
                <div
                    className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4"
                    id="lessonsGrid"
                >
                    {/* Card 1: Lectura */}
                    <div
                    className="lesson-card bg-white p-4 rounded-xl border border-slate-200/90 shadow-xs hover:shadow-md transition-all flex flex-col justify-between"
                    data-category="lectura"
                    >
                    <div>
                        <span className="inline-block px-2.5 py-0.5 rounded-full bg-slate-100 text-slate-700 border border-slate-200 text-[11px] font-bold tracking-wide uppercase mr-1.5">
                        Unidad 1
                        </span>
                        <span className="inline-block px-2.5 py-0.5 rounded-full bg-emerald-50 text-[#176c3f] border border-emerald-200 text-[11px] font-bold tracking-wide uppercase">
                        Lectura
                        </span>
                        <h3 className="font-display font-bold text-[16px] text-[#0d3b66] mt-2.5 leading-snug">
                        Lectura Crítica: Avances Científicos y Sociedad
                        </h3>
                        <div className="flex items-center gap-4 text-slate-500 text-xs font-medium mt-3">
                        <span className="flex items-center gap-1">
                            <span className="material-symbols-outlined text-[15px] text-slate-400">
                            schedule
                            </span>{" "}
                            15 min
                        </span>
                        <span className="flex items-center gap-1">
                            <span className="material-symbols-outlined text-[15px] text-slate-400">
                            assignment
                            </span>{" "}
                            4 ejercicios
                        </span>
                        </div>
                    </div>
                    <button className="mt-4 w-full py-2 px-4 rounded-lg bg-[#176c3f] hover:bg-[#125732] active:scale-[0.99] text-white text-xs font-bold transition-all shadow-xs flex items-center justify-center gap-1.5 cursor-pointer">
                        Continuar
                        <span className="material-symbols-outlined text-[15px]">
                        arrow_forward
                        </span>
                    </button>
                    </div>
                    {/* Card 2: Vocabulario */}
                    <div
                    className="lesson-card bg-white p-4 rounded-xl border border-slate-200/90 shadow-xs hover:shadow-md transition-all flex flex-col justify-between"
                    data-category="vocabulario"
                    >
                    <div>
                        <span className="inline-block px-2.5 py-0.5 rounded-full bg-slate-100 text-slate-700 border border-slate-200 text-[11px] font-bold tracking-wide uppercase mr-1.5">
                        Unidad 2
                        </span>
                        <span className="inline-block px-2.5 py-0.5 rounded-full bg-blue-50 text-[#0d3b66] border border-blue-200 text-[11px] font-bold tracking-wide uppercase">
                        Vocabulario
                        </span>
                        <h3 className="font-display font-bold text-[16px] text-[#0d3b66] mt-2.5 leading-snug">
                        Vocabulario Técnico: Expresiones Académicas UNAL
                        </h3>
                        <div className="flex items-center gap-4 text-slate-500 text-xs font-medium mt-3">
                        <span className="flex items-center gap-1">
                            <span className="material-symbols-outlined text-[15px] text-slate-400">
                            schedule
                            </span>{" "}
                            10 min
                        </span>
                        <span className="flex items-center gap-1">
                            <span className="material-symbols-outlined text-[15px] text-slate-400">
                            assignment
                            </span>{" "}
                            5 ejercicios
                        </span>
                        </div>
                    </div>
                    <button className="mt-4 w-full py-2 px-4 rounded-lg bg-[#176c3f] hover:bg-[#125732] active:scale-[0.99] text-white text-xs font-bold transition-all shadow-xs flex items-center justify-center gap-1.5 cursor-pointer">
                        Continuar
                        <span className="material-symbols-outlined text-[15px]">
                        arrow_forward
                        </span>
                    </button>
                    </div>
                    {/* Card 3: Gramática */}
                    <div
                    className="lesson-card bg-white p-4 rounded-xl border border-slate-200/90 shadow-xs hover:shadow-md transition-all flex flex-col justify-between"
                    data-category="gramatica"
                    >
                    <div>
                        <span className="inline-block px-2.5 py-0.5 rounded-full bg-slate-100 text-slate-700 border border-slate-200 text-[11px] font-bold tracking-wide uppercase mr-1.5">
                        Unidad 3
                        </span>
                        <span className="inline-block px-2.5 py-0.5 rounded-full bg-amber-50 text-amber-800 border border-amber-200 text-[11px] font-bold tracking-wide uppercase">
                        Gramática
                        </span>
                        <h3 className="font-display font-bold text-[16px] text-[#0d3b66] mt-2.5 leading-snug">
                        Gramática Aplicada: Estructuras Condicionales y Reportadas
                        </h3>
                        <div className="flex items-center gap-4 text-slate-500 text-xs font-medium mt-3">
                        <span className="flex items-center gap-1">
                            <span className="material-symbols-outlined text-[15px] text-slate-400">
                            schedule
                            </span>{" "}
                            20 min
                        </span>
                        <span className="flex items-center gap-1">
                            <span className="material-symbols-outlined text-[15px] text-slate-400">
                            assignment
                            </span>{" "}
                            6 ejercicios
                        </span>
                        </div>
                    </div>
                    <button className="mt-4 w-full py-2 px-4 rounded-lg bg-[#176c3f] hover:bg-[#125732] active:scale-[0.99] text-white text-xs font-bold transition-all shadow-xs flex items-center justify-center gap-1.5 cursor-pointer">
                        Continuar
                        <span className="material-symbols-outlined text-[15px]">
                        arrow_forward
                        </span>
                    </button>
                    </div>
                    {/* Card 4: Lectura */}
                    <div
                    className="lesson-card bg-white p-4 rounded-xl border border-slate-200/90 shadow-xs hover:shadow-md transition-all flex flex-col justify-between"
                    data-category="lectura"
                    >
                    <div>
                        <span className="inline-block px-2.5 py-0.5 rounded-full bg-slate-100 text-slate-700 border border-slate-200 text-[11px] font-bold tracking-wide uppercase mr-1.5">
                        Unidad 4
                        </span>
                        <span className="inline-block px-2.5 py-0.5 rounded-full bg-emerald-50 text-[#176c3f] border border-emerald-200 text-[11px] font-bold tracking-wide uppercase">
                        Lectura
                        </span>
                        <h3 className="font-display font-bold text-[16px] text-[#0d3b66] mt-2.5 leading-snug">
                        Lectura Rápida: Artículos Universitarios Internacionales
                        </h3>
                        <div className="flex items-center gap-4 text-slate-500 text-xs font-medium mt-3">
                        <span className="flex items-center gap-1">
                            <span className="material-symbols-outlined text-[15px] text-slate-400">
                            schedule
                            </span>{" "}
                            25 min
                        </span>
                        <span className="flex items-center gap-1">
                            <span className="material-symbols-outlined text-[15px] text-slate-400">
                            assignment
                            </span>{" "}
                            6 ejercicios
                        </span>
                        </div>
                    </div>
                    <button className="mt-4 w-full py-2 px-4 rounded-lg bg-[#176c3f] hover:bg-[#125732] active:scale-[0.99] text-white text-xs font-bold transition-all shadow-xs flex items-center justify-center gap-1.5 cursor-pointer">
                        Continuar
                        <span className="material-symbols-outlined text-[15px]">
                        arrow_forward
                        </span>
                    </button>
                    </div>
                    {/* Card 5: Vocabulario */}
                    <div
                    className="lesson-card bg-white p-4 rounded-xl border border-slate-200/90 shadow-xs hover:shadow-md transition-all flex flex-col justify-between"
                    data-category="vocabulario"
                    >
                    <div>
                        <span className="inline-block px-2.5 py-0.5 rounded-full bg-slate-100 text-slate-700 border border-slate-200 text-[11px] font-bold tracking-wide uppercase mr-1.5">
                        Unidad 5
                        </span>
                        <span className="inline-block px-2.5 py-0.5 rounded-full bg-blue-50 text-[#0d3b66] border border-blue-200 text-[11px] font-bold tracking-wide uppercase">
                        Vocabulario
                        </span>
                        <h3 className="font-display font-bold text-[16px] text-[#0d3b66] mt-2.5 leading-snug">
                        Vocabulario Coloquial y Modismos en Contexto
                        </h3>
                        <div className="flex items-center gap-4 text-slate-500 text-xs font-medium mt-3">
                        <span className="flex items-center gap-1">
                            <span className="material-symbols-outlined text-[15px] text-slate-400">
                            schedule
                            </span>{" "}
                            15 min
                        </span>
                        <span className="flex items-center gap-1">
                            <span className="material-symbols-outlined text-[15px] text-slate-400">
                            assignment
                            </span>{" "}
                            4 ejercicios
                        </span>
                        </div>
                    </div>
                    <button className="mt-4 w-full py-2 px-4 rounded-lg bg-[#176c3f] hover:bg-[#125732] active:scale-[0.99] text-white text-xs font-bold transition-all shadow-xs flex items-center justify-center gap-1.5 cursor-pointer">
                        Continuar
                        <span className="material-symbols-outlined text-[15px]">
                        arrow_forward
                        </span>
                    </button>
                    </div>
                    {/* Card 6: Gramática */}
                    <div
                    className="lesson-card bg-white p-4 rounded-xl border border-slate-200/90 shadow-xs hover:shadow-md transition-all flex flex-col justify-between"
                    data-category="gramatica"
                    >
                    <div>
                        <span className="inline-block px-2.5 py-0.5 rounded-full bg-slate-100 text-slate-700 border border-slate-200 text-[11px] font-bold tracking-wide uppercase mr-1.5">
                        Unidad 6
                        </span>
                        <span className="inline-block px-2.5 py-0.5 rounded-full bg-amber-50 text-amber-800 border border-amber-200 text-[11px] font-bold tracking-wide uppercase">
                        Gramática
                        </span>
                        <h3 className="font-display font-bold text-[16px] text-[#0d3b66] mt-2.5 leading-snug">
                        Gramática Práctica: Conectores Lógicos y Cohesión Textual
                        </h3>
                        <div className="flex items-center gap-4 text-slate-500 text-xs font-medium mt-3">
                        <span className="flex items-center gap-1">
                            <span className="material-symbols-outlined text-[15px] text-slate-400">
                            schedule
                            </span>{" "}
                            18 min
                        </span>
                        <span className="flex items-center gap-1">
                            <span className="material-symbols-outlined text-[15px] text-slate-400">
                            assignment
                            </span>{" "}
                            8 ejercicios
                        </span>
                        </div>
                    </div>
                    <button className="mt-4 w-full py-2 px-4 rounded-lg bg-[#176c3f] hover:bg-[#125732] active:scale-[0.99] text-white text-xs font-bold transition-all shadow-xs flex items-center justify-center gap-1.5 cursor-pointer">
                        Continuar
                        <span className="material-symbols-outlined text-[15px]">
                        arrow_forward
                        </span>
                    </button>
                    </div>
                </div>
                </div>
                {/* ================= INSTITUTIONAL FOOTER (Idéntico a SCREEN_13) ================= */}

                <div className="pointer-events-none relative z-10 flex h-72 w-full shrink-0 justify-center sm:h-80">
                    <img
                    src={NachoLecc}
                    alt="Nacho saludando debajo de las lecciones"
                    className="h-full w-auto max-w-full object-contain object-bottom drop-shadow-sm"
                    />
                </div>

            </div>


    </>
  );
}
