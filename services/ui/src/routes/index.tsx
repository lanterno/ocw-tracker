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
            else if (h.endsWith('home.space')) window.location.href = `${proto}//home.space${p}`;
            else if (h.includes('.nip.io')) window.location.href = `${proto}//dash.${h.split('.').slice(-6).join('.')}${p}`;
            else window.location.href = 'http://localhost:6005';
          }}
          class="btn btn-ghost btn-sm"
        >
          <svg class="home-mark" viewBox="0 0 100 100" width="1.15em" height="1.15em" aria-hidden="true" style={{ verticalAlign: "-0.2em", flex: "none" }}><path d="M8 52 L50 14 L92 52 V92 H8 Z" fill="currentColor"/><path d="M36 92 V66 a14 14 0 0 1 28 0 V92 Z" fill="#ffcf6e"/></svg>
          <span lang="ar">البيت</span>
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
