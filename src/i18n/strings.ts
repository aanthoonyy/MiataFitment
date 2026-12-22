// Every piece of text a person reads (CONVENTIONS.md §6). Components reference
// these rather than holding prose, which also makes it impossible to key
// behaviour off a label — see §8.
//
// Only prose lives here. Domain tags ("FL", "front"), identifiers (storage
// keys, routes, .glb paths) and Tailwind classes are not text and belong with
// the code that uses them.

export const STRINGS = {
  brand: {
    name: "Miata Fitment",
    logoAlt: "Miata Fitment Logo",
  },

  common: {
    error: "Error",
    success: "Success",
    cancel: "Cancel",
    close: "Close",
  },

  visualizer: {
    copyShareLink: "Copy share link",
    copied: "Copied!",
    openSettings: "Open settings",
    loadingCar: "Loading your Miata…",
  },

  numberField: {
    increase: "Increase {label}",
    decrease: "Decrease {label}",
    flipSign: "Switch {label} between plus and minus",
    limits: "Goes from {min} to {max}",
  },

  crash: {
    pageTitle: "Something broke",
    pageBlurb: "Your build is saved in this browser. Reloading usually fixes it.",
    reload: "Reload",
    panelBlurb: "This tab hit a problem. The rest of the app still works.",
    retry: "Try again",
  },

  notices: {
    undo: "Undo",
    openedSharedBuild: "Opened a shared build",
    loadedBuild: "Loaded {name}",
    fitmentReset: "Fitment reset to stock",
    copyFailed: "Couldn’t copy the link. Your browser blocked it.",
    signOutFailed: "Couldn’t log you out. Check your connection and try again.",
    garageLoadFailed: "Couldn’t load your garage. Check your connection and try again.",
    garageSaveFailed: "Couldn’t save that build. Check your connection and try again.",
    garageDeleteFailed: "Couldn’t delete that build. Check your connection and try again.",
  },

  settings: {
    title: "Settings",
    resetFitment: "Reset fitment to stock",
    tabs: {
      alignment: "Alignment",
      wheels: "Wheels",
      tires: "Tires",
      car: "Car",
      garage: "Garage",
      settings: "Settings",
    },
  },

  units: {
    inches: "in",
    millimetres: "mm",
    percent: "%",
    millimetreValue: "{value} mm",
    inchValue: "{value}″",
    degreeValue: "{value}°",
  },

  alignment: {
    frontTitle: "Front Suspension",
    rearTitle: "Rear Suspension",
    rideHeight: "Ride Height",
    camber: "Camber",
    caster: "Caster",
    toe: "Toe",
    stockValue: "Stock ({value})",
    simulateBounce: "Simulate Bounce",
  },

  wheels: {
    frontTitle: "Front",
    rearTitle: "Rear",
    matchFront: "Match front",
    width: "Width",
    diameter: "Diameter",
    offset: "Offset",
    spacer: "Spacer",
    finishTitle: "Design",
    design: "Wheel Design",
    designPlaceholder: "Select a wheel design",
    changeDesign: "Change",
    threePiece: "3-piece",
    color: "Color",
    // A one-piece wheel is coloured as a whole, so its only row isn't "Face".
    wholeWheel: "Wheel",
    parts: {
      face: "Face",
      lip: "Lip",
      hardware: "Hardware",
    },
    surfaces: {
      chrome: "Chrome",
      gloss: "Gloss",
      satin: "Satin",
    },
    colors: {
      silver: "Silver",
      gunmetal: "Gunmetal",
      black: "Black",
      white: "White",
      bronze: "Bronze",
      gold: "Gold",
      red: "Red",
    },
  },

  tires: {
    frontTitle: "Front Tires",
    rearTitle: "Rear Tires",
    width: "Width",
    sidewall: "Sidewall",
  },

  car: {
    selectionTitle: "Car Selection",
    generation: "Miata Generation",
    generationPlaceholder: "Select a generation",
    generationBlurb:
      "Select your Miata generation to view and customize its fitment settings. Each generation has unique wheel wells and suspension geometry.",
    generations: {
      na: "NA Miata (1989–1997)",
      nb: "NB Miata (1998–2005)",
      nc: "NC Miata (2006–2015)",
      nd: "ND Miata (2016–Present) (IN TEST)",
    },

    suspensionTitle: "Suspension",
    springRate: "Spring Rate",
    springPresets: {
      floaty: "Floaty",
      stockish: "Stock-ish",
      coilover: "Coilover",
      stancy: "Stancy",
    },
    springRateBlurb: "Higher rates feel stiffer and settle faster; lower rates bounce more.",
    springRateWip: "NOTE",
    springRateWipRest: " this is very WIP and very simplified",

    customizationTitle: "Car Customization",
    color: "Paint Color",
    colorBrightness: "Brightness",
    colorMetallic: "Metallic flake",
    colors: {
      classicRed: "Classic Red",
      marinerBlue: "Mariner Blue",
      britishRacingGreen: "British Racing Green",
      sunburstYellow: "Sunburst Yellow",
      crystalWhite: "Crystal White",
      brilliantBlack: "Brilliant Black",
      silverStone: "Silver Stone",
    },
    bodyPartNames: {
      WingsWest: "WW Inspired",
      GarageVary1: "GV Type I Inspired",
      GarageVaryN: "GV Type N Inspired",
      MazdaspeedType2: "MS Type II Inspired",
      USRacingSports: "USRS Inspired",
      Bomex: "BX Inspired",
      BomexBigMouth: "BX Big Mouth Inspired",
      Bomex2Light: "BX 2Light Inspired",
      M21001: "M2 1001 Inspired",
      RacingBeat: "RB Inspired",
      EastBear: "EB Inspired",
      RSActive: "RSA Inspired",
      RSActive1: "RSA Type I Inspired",
      RSActive2: "RSA Type II Inspired",
      RSActive3: "RSA Type III Inspired",
      DCuatro: "DC Inspired",
      TBOLip: "TBO Lip Inspired",
      NUELip: "NUE Lip Inspired",
      TRAPLip: "TRAP Lip Inspired",
      VitaloniCalifornia: "Vitaloni Inspired",
      VitaloniCaliforniaBlack: "Vitaloni Black Inspired",
      VitaloniCaliforniaChrome: "Vitaloni Chrome Inspired",
      VitaloniBabyTurbo: "Vitaloni Baby Turbo Inspired",
      M21028Mirror: "M2 1028 Inspired",
      RunaboutM2: "Runabout M2 Inspired",
      APRGT3: "APR GT3 Inspired",
      CornsV2: "Corn's V2 Inspired",
      JassClassic: "Jass Classic Inspired",
      stock: "Stock",
      FrontBarAK: "AK Style",
      FrontBarBN: "BN Inspired",
      FrontBarHY: "HY Style",
      FrontBarLip1: "Lip 1",
      FrontBarLip2: "Lip 2",
      FrontBarLip3: "Lip 3",
      FrontBarPitcrew: "Pitcrew",
      RearBarBN: "BN Inspired",
      RearBarCut: "Cut Bumper",
      RearBarPitcrew: "Pitcrew",
      RearBarPitcrew2: "Pitcrew 2",
      GuardAK: "AK Style",
      GuardLipped: "Lipped",
      FrontFlare: "Overfenders",
      FrontFlareAK: "AK Style",
      RearFlare: "Overfenders",
      RearFlareAK: "AK Style",
      RearFlareBL: "BL Style",
      SideskirtsAK: "AK Style",
      SideskirtsBN: "BN Inspired",
      SideskirtsFW: "FW Style",
      RoofOEM: "OEM Hardtop",
      RoofPC: "PC Hardtop",
      RoofFastback: "Fastback",
      SpoilerDuck: "Ducktail",
      SpoilerLip1: "Lip Spoiler",
      HeadlightsPitcrew: "Pitcrew",
      Rack: "Luggage Rack",
    },
    bodySlots: {
      bumperFront: "Front Bumper",
      bumperRear: "Rear Bumper",
      fendersFront: "Front Guards",
      flaresFront: "Front Flares",
      flaresRear: "Rear Flares",
      skirts: "Side Skirts",
      roof: "Roof",
      wing: "Spoiler",
      headlights: "Headlights",
      rack: "Boot Rack",
      mirrors: "Mirrors",
    },
    bodyLoadFailed: "Couldn’t load the selected bodywork.",
    bodyLoadFailedPrevious: "Couldn’t load the selected bodywork. Previous bodywork is still shown.",
    retryBody: "Retry bodywork",
    customizationBlurb:
      "Paint, wheel design and body parts only change how the car is drawn, so sizing and fitment are unaffected. Body kit accuracy is not guaranteed.",
  },

  account: {
    title: "Account",
    signIn: "Sign in",
    createAccount: "Create account",
    guestNoticeTitle: "Saved in this browser only",
    guestNotice:
      "Your garage and settings are kept on this device. If you want them to persist across browsers and devices, please create an account.",
    signedInAs: "Signed in as {name}",
    signedOut: "Not signed in. Your garage and settings are saved in this browser only.",
    fallbackName: "User",
    settingsTitle: "Settings",
    metricUnits: "Metric units",
    metricBlurb: "Switch between imperial and metric",
    showRake: "Rake indicator",
    showRakeBlurb: "Show how far the nose sits below the tail.",
    showGround: "Floor grid",
    showGroundBlurb: "Show the grid the tires stand on.",
    showBubbles: "Background bubbles",
    showBubblesBlurb: "Show the bubbles floating behind the car.",
    rakeLabel: "Rake",
    rakeNoseDown: "nose down",
    rakeNoseUp: "nose up",
    rakeLevel: "level",
    logout: "Logout",
  },

  garage: {
    title: "Garage",
    blurb: "Save up to {maxSaves} configurations. Load them anytime.",
    usage: "{count}/{maxSaves} used",
    untitled: "Untitled",
    nameTaken: "A config with this name already exists — overwrite it?",
    limitReached: "You've hit the {maxSaves}-save limit. Delete one to save a new config.",
    nameTip: "Tip: include wheel/tire/alignment in the name.",
    empty: "No saved configs yet. Save one above and it’ll show up here.",
    nameLabel: "Name this config",
    namePlaceholder: 'e.g. "Track 15x8 +25 205/50"',
    save: "Save",
    overwriteAction: "Overwrite…",
    overwrite: "Overwrite",
    load: "Load",
    delete: "Delete",
    deleteTitle: "Delete this config?",
    deleteBlurb: "{name} will be gone for good.",
    overwriteTitle: "Overwrite existing config?",
    overwriteBlurb: "This will replace the saved config named {name} with your current settings.",
  },

  auth: {
    headings: {
      login: "Welcome back",
      signup: "Create your account",
      reset: "Reset password",
    },
    subheadings: {
      login: "Sign in to access your saved setups and the visualizer.",
      signup: "Create an account to save wheel/tire setups and come back anytime.",
      reset: "We’ll send you a reset link to get back in.",
    },
    submit: {
      login: "Sign In",
      signup: "Create Account",
      reset: "Send Reset Email",
    },
    email: "Email Address",
    password: "Password",
    displayName: "Display name",
    forgotPassword: "Forgot password?",
    needAccount: "Need an account? Sign up",
    haveAccount: "Have an account? Sign in",
    backToSignIn: "Back to sign in",
    accountCreated: "Success! Account created. You can now sign in.",
    resetEmailSent: "Password reset email sent! Check your inbox.",
    loggedInAs: "Logged in as: {name}",
    errorDetail: "Error: {message}",
  },

  resetPassword: {
    title: "Set New Password",
    newPassword: "New Password",
    confirmPassword: "Confirm New Password",
    backToLogin: "Back to Login",
    blurb: "Enter your new password below.",
    verifying: "Verifying reset link...",
    invalidLinkTitle: "Invalid Link",
    expiredLink: "Invalid or expired reset link. Please request a new one.",
    invalidSession: "This reset link is invalid. Please request a new one.",
    mismatchInline: "Passwords do not match",
    updated: "Password updated successfully! Redirecting to login...",
    updating: "Updating...",
    update: "Update Password",
    newPasswordPlaceholder: "At least 6 characters",
    confirmPlaceholder: "Re-enter your password",
  },

  support: {
    open: "Support the project",
    kicker: "Solo project · No funding",
    title: "Keep Miata Fitment rolling",
    blurb:
      "Miata Fitment is free and open source, built by one person. Grab a sticker to help cover hosting, or help out on GitHub.",
    stickerAlt: "Miata Fitment sticker",
    buySticker: "Buy a sticker",
    stickersSoldOut: "Stickers sold out",
    starRepo: "Star on GitHub",
    openIssue: "Report an issue",
    dismiss: "Start building",
  },

  shop: {
    wheels: "Shop Matching Wheels",
    tires: "Shop Matching Tires",
    suspension: "Shop Coilovers",
  },
} as const;

/**
 * Fills `{name}` placeholders in a string from STRINGS.
 *
 * Placeholders with no matching value are left alone rather than blanked, so a
 * missing one shows up in the UI instead of silently disappearing.
 */
export function t(template: string, values: Readonly<Record<string, string | number>>): string {
  return template.replace(/\{(\w+)\}/g, (placeholder, key: string) =>
    key in values ? String(values[key]) : placeholder,
  );
}
