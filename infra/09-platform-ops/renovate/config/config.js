module.exports = {
    platform: 'github',

    repositories: [
        'buenhyden/hy-home.docker',
    ],

    requireConfig: 'required',
    onboarding: false,

    allowedCommands: [
        '^bash scripts/operations/sync-tech-stack-versions\\.sh --write$',
        '^bash scripts/operations/sync-update-ledger\\.sh --write$',
    ],

    allowScripts: false,

    // Docker Hub answers 403 to anonymous tag pages past 10 (100 tags each).
    // Without this limit Renovate falls back to a lookup that has no release
    // timestamps, so minimumReleaseAge does not hold the update (POL-0086).
    dockerMaxPages: 10,
};
