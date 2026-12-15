import { component$ } from '@builder.io/qwik';

export default component$(() => {
  return (
    <div class="min-h-screen bg-base-200 text-base-content">
      {/* Top Navigation */}
      <div class="navbar bg-base-100 px-6 py-3 border-b border-base-300 flex justify-between items-center">
        <span class="font-bold text-lg">Classophile</span>
        <a
          href="javascript:void(0)"
          onClick$={() => {
            const h = window.location.hostname;
            const proto = window.location.protocol;
            const p = window.location.port ? `:${window.location.port}` : '';
            if (h.endsWith('elghareeb.space')) window.location.href = `${proto}//home.elghareeb.space${p}`;
            else window.location.href = 'http://localhost:6005';
          }}
          class="btn btn-ghost btn-sm"
        >
          <svg class="home-mark" viewBox="9 1 93 93" width="1.15em" height="1.15em" aria-hidden="true" style={{ verticalAlign: "-0.2em", flex: "none" }}><path d="M80 2 L82.4 9.6 L90 12 L82.4 14.4 L80 22 L77.6 14.4 L70 12 L77.6 9.6 Z" fill="#ffcf6e"/><g transform="rotate(30 50 52) translate(50 52) scale(.9) translate(-50 -52)"><path d="M46 50 C32 42 16 38 1 40 C16 26 34 28 46 37 Z M54 37 C66 28 84 26 99 40 C84 38 68 42 54 50 Z M53 52 C55 68 60 82 66 96 C58 88 53 80 50 73 C47 80 42 88 34 96 C40 82 45 68 47 52 Z M50 20 C55 20 57 26 57 32 C57 44 55 54 52 60 L48 60 C45 54 43 44 43 32 C43 26 45 20 50 20 Z M48 21 L50 15.5 L52 21 Z" fill="currentColor"/><ellipse cx="50" cy="27.5" rx="4.2" ry="3.4" fill="#e0763a"/></g></svg>
          <span>Voyager</span>
        </a>
      </div>
      <div class="container mx-auto px-4 py-12">
        {/* Hero Section */}
        <div class="text-center mb-10">
          <h1 class="text-4xl font-bold mb-4">Find the Best Free Online Courses</h1>
          <p class="text-lg text-gray-600">
            Search across edX, MIT OCW, and more — all in one place.
          </p>
        </div>

        {/* Search Bar */}
        <div class="flex justify-center mb-8">
          <input
            type="text"
            placeholder="Search for a course..."
            class="input input-bordered w-full max-w-xl"
          />
        </div>

        {/* Placeholder for Search Results */}
        <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
          {[1, 2, 3].map((id) => (
            <div key={id} class="card bg-base-100 shadow-xl">
              <div class="card-body">
                <h2 class="card-title">Course Title {id}</h2>
                <p>Short description of the course goes here.</p>
                <div class="card-actions justify-end">
                  <button class="btn btn-primary btn-sm">View</button>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
});
