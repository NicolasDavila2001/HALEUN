import { useNavigate } from 'react-router-dom';
import nachoHome from '../assets/Nacho_Menu.png';
import nachoAdmin from '../assets/Nacho_Admin.png';
import { useAuth } from '../context/AuthContext';
import { useI18n } from '../context/I18nContext';
import { createAdminSessionApi } from '../services/api';

const studentOptions = [
  {
    path: '/lecciones',
    chooseModelFirst: true,
    title: 'home.lessonsTitle',
    description: 'home.lessonsDesc',
    icon: 'menu_book',
    color: 'green',
  },
  {
    path: '/categorias',
    chooseModelFirst: true,
    title: 'home.conversationTitle',
    description: 'home.conversationDesc',
    icon: 'mic',
    color: 'navy',
  },
  {
    path: '/examen',
    title: 'home.examTitle',
    description: 'home.examDesc',
    icon: 'emoji_events',
    color: 'maroon',
  },
];

const adminOptions = [
  {
    adminPath: '/admin/learning/unit/',
    title: 'home.adminCurriculumTitle',
    description: 'home.adminCurriculumDesc',
    icon: 'menu_book',
    color: 'green',
  },
  {
    adminPath: '/admin/learning/user/',
    title: 'home.adminUsersTitle',
    description: 'home.adminUsersDesc',
    icon: 'group',
    color: 'navy',
  },
  {
    adminPath: '/admin/learning/level/',
    title: 'home.adminLevelsTitle',
    description: 'home.adminLevelsDesc',
    icon: 'stairs',
    color: 'maroon',
  },
  {
    adminPath: '/admin/learning/diagnosticexam/',
    title: 'home.adminExamsTitle',
    description: 'home.adminExamsDesc',
    icon: 'quiz',
    color: 'green',
  },
  {
    path: '/administracion/speech',
    title: 'home.adminSpeechTitle',
    description: 'home.adminSpeechDesc',
    icon: 'record_voice_over',
    color: 'maroon',
  },
];

const optionColors = {
  green: {
    card: 'hover:border-unal-green/50',
    stripe: 'from-unal-green to-emerald-500',
    icon: 'bg-unal-green/15 text-unal-green group-hover:bg-unal-green group-hover:text-white',
    title: 'group-hover:text-unal-green-dark',
  },
  navy: {
    card: 'hover:border-unal-navy/40',
    stripe: 'from-unal-navy to-sky-500',
    icon: 'bg-unal-navy/10 text-unal-navy group-hover:bg-unal-navy group-hover:text-white',
    title: 'group-hover:text-blue-700',
  },
  maroon: {
    card: 'hover:border-unal-maroon/40',
    stripe: 'from-unal-maroon to-amber-500',
    icon: 'bg-unal-maroon/10 text-unal-maroon group-hover:bg-unal-maroon group-hover:text-white',
    title: 'group-hover:text-unal-maroon',
  },
};

export default function Home() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const { t } = useI18n();
  const isAdministrator = user?.role === 'administrator';
  const homeOptions = isAdministrator ? adminOptions : studentOptions;

  return (
    <div className="relative flex-1 w-full min-w-0 bg-background">
      <main className="relative flex min-h-full flex-col overflow-hidden bg-gradient-to-b from-[#f8fafc] via-[#f0f7ea]/35 to-[#f8fafc] px-4 py-5 sm:px-8 sm:py-6">
        <div className="pointer-events-none absolute -left-16 -top-16 h-64 w-64 rounded-full bg-unal-green/5 blur-3xl" />
        <div className="pointer-events-none absolute -right-20 top-1/3 h-80 w-80 rounded-full bg-unal-navy/5 blur-3xl" />

        <div className="z-10 mx-auto mb-4 shrink-0 text-center">
          <h1 className="font-display text-2xl font-bold leading-tight tracking-tight text-unal-navy sm:text-3xl md:text-[32px]">
            {isAdministrator ? t('home.adminGreeting') : t('home.greetingPrefix')} <span className="inline-block text-unal-green">HALEUN</span>!
          </h1>
          <p className="mt-0.5 font-sans text-xs font-medium text-slate-600 sm:text-sm md:text-base">
            {isAdministrator ? t('home.adminQuestion') : t('home.question')}
          </p>
        </div>

        <section className="z-10 mx-auto grid w-full max-w-[1200px] flex-1 grid-cols-1 items-stretch gap-5 md:min-h-[480px] md:grid-cols-2 md:gap-8">
          <div className="flex min-h-[440px] flex-col gap-4 md:min-h-0">
            {homeOptions.map((option) => {
              const colors = optionColors[option.color];
              return (
                <button
                  key={option.path || option.adminPath}
                  className={`group relative flex ${isAdministrator ? 'min-h-[96px]' : 'min-h-[132px]'} flex-1 items-center gap-5 overflow-hidden rounded-2xl border-2 border-transparent bg-white p-5 text-left shadow-sm transition-all duration-200 hover:bg-slate-50/80 hover:shadow-md sm:p-6 ${colors.card}`}
                  type="button"
                  onClick={() => {
                    if (isAdministrator && option.adminPath) {
                      createAdminSessionApi()
                        .then(() => window.location.assign(option.adminPath))
                        .catch(() => {
                          // Keep the HALEUN JWT session if the bridge fails.
                        });
                      return;
                    }
                    navigate(
                      option.chooseModelFirst ? '/modelos' : option.path,
                      option.chooseModelFirst ? { state: { returnTo: option.path } } : undefined,
                    );
                  }}
                >
                  <span className={`absolute inset-x-0 top-0 h-1 bg-gradient-to-r ${colors.stripe}`} />
                  <span className={`flex h-14 w-14 shrink-0 items-center justify-center rounded-xl shadow-inner transition-all group-hover:scale-105 sm:h-16 sm:w-16 ${colors.icon}`}>
                    <span className="material-symbols-outlined text-[30px] sm:text-[34px]">{option.icon}</span>
                  </span>
                  <span className="min-w-0">
                    <span className={`block font-display text-lg font-bold text-unal-navy transition-colors sm:text-xl ${colors.title}`}>
                      {t(option.title)}
                    </span>
                    <span className="mt-1 block text-sm text-slate-500">{t(option.description)}</span>
                  </span>
                  <span className="material-symbols-outlined ml-auto shrink-0 text-[22px] text-slate-400 transition-transform group-hover:translate-x-1">
                    arrow_forward
                  </span>
                </button>
              );
            })}
          </div>
          <div className="relative flex min-h-[300px] items-center justify-center md:min-h-0">
            <div className="absolute h-64 w-64 rounded-full bg-unal-green/20 blur-3xl md:h-80 md:w-80" />
            <img
              alt="Búho mascota de la Universidad Nacional"
              className="relative h-[300px] w-full object-contain drop-shadow-md transition-transform duration-300 hover:scale-[1.03] md:h-full md:max-h-[560px]"
              src={isAdministrator ? nachoAdmin : nachoHome}
            />
          </div>


        </section>
      </main>
    </div>
  );
}
