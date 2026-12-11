# Codebase Memory Map — `api-forger`

> Read this map first to jump straight to exact files & line ranges. Keep < 8 KB.
> Refresh index after structural edits: `python .agents/scripts/update_memory.py`

## Architecture & Task Routing

- **CLI, SDK & Wizard**: `__init__.py` + `sdk.py` (`create_project`, `add_features`, `list_templates`, `list_models`); `cli.py` (`create-project` w/ `--yes`/`--json`, `add-feature`, `list-templates`, `list-models`, `list-plugins`, `install-skill`; `__main__.py` runs `cli()`); `interactive.py` (`run_interactive_wizard`).
- **Config & Validation**: `config.py` (`ProjectConfig`, `default_apps`, `get_requirements`, `summary_dict`); `validators.py` (`apply_auto_corrections` enables Redis for Celery, `validate_config`).
- **Generators** (`generators/__init__.py` -> `get_generator()`):
  - `drf`: `simple` (`SimpleDRFGenerator`), `layered` (`LayeredDRFGenerator`, sub-packaged app dirs), `feature-based` (`FeatureBasedDRFGenerator`, `apps/common/` + domain apps).
  - `modular-monolith`: `ModularMonolithGenerator` (`generators/modular_monolith.py`: `config/settings/{base,development,production,test}.py`, `apps/<mod>/{models,serializers,views,services,selectors,repositories,tests}`, `shared/`, `infrastructure/`, `tests/{integration,e2e}`, `scripts/`, `requirements/{base,development,production}.txt`, `.env.example`).
  - `microservices`: `IndependentServicesGenerator` (`services/<svc>_service/`) & `MonorepoGenerator` (`services/<svc>/`, `shared/`, `infra/`, `docker/`); override `BaseGenerator.generate()` (only apply `--docker` and `--github-actions`).
- **Features, UI & Plugins**: `features/injector.py` (`ProjectDetector`, `FeatureInjector` for `add-feature`, supports split `requirements/`), `deployment.py` (Heroku/Railway/Render), `makefile.py`, `model_templates.py` (`user_profile`, `product`, `blog`, `order`, `notification`), `utils/{console,file_ops,naming}.py` (includes `singularize`), `plugins.py` (`PluginManager`).

<!-- AST_INDEX_START -->
### `api_forge/` Symbol Index

- cli.py (657L): cli:50; create_project:132; list_templates:342; list_models:379; add_feature:432; list_plugins:543; SKILL_AGENT_PATHS:590; install_skill:611
- config.py (256L): ArchitectureType:17; TemplateStyle:25; AuthType:33; DatabaseType:41; _generate_secret_key:48; ProjectConfig:57[project_dir:110,is_microservices:115,is_drf:119,is_modular_monolith:123,uses_postgres:127,uses_jwt:131,uses_session_auth:135,default_apps:139,get_requirements:150,get_split_requirements:197,summary_dict:224]
- features/deployment.py (336L): DeploymentGenerator:19[generate:27,_generate_heroku:40,_write_heroku_settings:125,_generate_railway:155,_generate_render:207,_ensure_deploy_requirements:318]
- features/injector.py (537L): ProjectDetector:22[info:38,is_valid_project:44,_detect:47]; FeatureInjector:109[changes:127,_log_change:130,_log_skip:134,_resolve_requirements_file:139,_add_to_requirements:147,_add_to_installed_apps:168,add_docker:198,add_celery:267,add_swagger:309,add_github_actions:339,add_redis:399,add_deployment:412,add_makefile:445,add_model_templates:474]; INJECTABLE_FEATURES:506; DEPLOY_FEATURES:533
- features/makefile.py (170L): MakefileGenerator:16[generate:24,_docker_targets:150]
- features/model_templates.py (1084L): AVAILABLE_TEMPLATES:24; ModelTemplateGenerator:48[generate:56,_gen_user_profile:81,_gen_product:261,_gen_blog:517,_gen_notification:711,_gen_order:887,_write_apps_config:1072]
- generators/__init__.py (48L): get_generator:14
- generators/base.py (1612L): BaseGenerator:31[create_apps:61,get_app_names:66,generate:72,_prepare_directory:112,_create_project_skeleton:130,_create_config:147,_write_manage_py:185,_write_settings:220,_format_local_apps:477,_write_urls:585,_write_wsgi_asgi:642,_create_env_files:715,_create_requirements:804,_create_support_files:818,_write_gitignore:823,_write_readme:890,_apply_features:1009,_generate_makefile:1027,_generate_deployment:1032,_generate_model_templates:1037,_generate_docker:1042,_generate_github_actions:1160,_ci_requirements_file:1216,_ci_django_env:1219,_get_version:1225,_create_simple_app:1593]
- generators/drf/feature_based.py (139L): FeatureBasedDRFGenerator:16[get_app_names:19,create_apps:25,_create_common_app:37]
- generators/drf/layered.py (191L): LayeredDRFGenerator:18[get_app_names:21,create_apps:24,_create_layered_app:32]
- generators/drf/simple.py (29L): SimpleDRFGenerator:16[get_app_names:19,create_apps:23]
- generators/microservices/independent.py (513L): IndependentServicesGenerator:44[get_app_names:52,generate:55,_generate_service:87,_write_service_settings:216,_get_service_db_config:338,_write_service_urls:358,_write_service_env:384,_create_root_files:403,_apply_independent_features:445,_generate_independent_docker:452,create_apps:512]
- generators/microservices/monorepo.py (541L): MonorepoGenerator:51[get_app_names:58,generate:61,_create_shared_package:96,_generate_service:235,_write_service_settings:307,_get_db_config:384,_write_service_urls:396,_create_infra:407,_create_root_files:434,_apply_monorepo_features:491,_generate_monorepo_docker:498,create_apps:540]
- generators/modular_monolith.py (936L): ModularMonolithGenerator:27[get_app_names:30,_create_project_skeleton:35,create_apps:52,_write_settings:65,_build_rest_framework_config:232,_create_domain_module:258,_create_shared_packages:452,_create_infrastructure_packages:591,_create_root_tests:725,_create_scripts:764,_write_package_map:780,_create_env_files:796,_create_requirements:870,_write_readme:890]
- interactive.py (334L): run_interactive_wizard:31; _ask_*prompts:90-334
- plugins.py (175L): EP_GENERATORS:33; EP_FEATURES:34; EP_MODEL_TEMPLATES:35; PluginInfo:42; PluginManager:56[discover:73,get_generators:101,get_features:106,get_model_templates:111,load_plugin:116,get_all_discovered:142,has_plugins:151,summary:156]; get_plugin_manager:170
- sdk.py (268L): GenerationResult:76[to_dict:88]; FeatureInjectionResult:103[to_dict:112]; list_templates:123; list_models:128; create_project:135; add_features:211
- utils/console.py (333L): quiet_console:27; select_option:268
- utils/file_ops.py (213L): TEMPLATES_DIR:21; get_template_env:24; FileTracker:46[total_files:61,add_file:64,add_dir:67,get_relative_paths:70]; create_directory:83; create_file:113; render_template:155; remove_directory:192; ensure_init_file:201
- utils/naming.py (183L): to_snake_case:14; to_pascal_case:37; to_camel_case:52; to_title_case:66; sanitize_name:79; to_app_label:118; to_class_name:132; pluralize:143; singularize:164
- validators.py (301L): WINDOWS_MAX_PATH:44; ValidationError:47; ValidationResult:56[add_error:63,add_warning:66,is_valid:70,raise_if_invalid:73]; validate_project_name:82; validate_service_name:143; validate_output_directory:170; validate_config:208; apply_auto_corrections:286

### `tests/` Symbol Index

- conftest.py (57L): tmp_output_dir:13; default_config:24; jwt_config:33; full_config:44
- smoke_test_add_feature.py (78L)
- test_add_feature.py (197L): generated_project:17; TestProjectDetector; TestFeatureInjector; TestPluginSystem; TestAddFeatureCLI
- test_cli.py (62L): TestCLIHelp; TestCreateProject
- test_modular_monolith.py (219L): TestModularMonolithConfig; TestModularMonolithGeneration; TestModularMonolithFeatureInjectionAndCLI
- test_naming.py (113L): TestToSnakeCase; TestToPascalCase; TestToCamelCase; TestToTitleCase; TestSanitizeName; TestPluralize; TestSingularize
- test_phase4.py (300L): TestCustomApps; TestModelTemplates; TestDeployment; TestMakefile; TestConfigSummary; TestNewCLICommands
- test_sdk_and_global_cli.py (128L): TestPythonLibrarySDK; TestAgentFriendlyCLI
- test_validators.py (148L): TestProjectNameValidation; TestServiceNameValidation; TestConfigValidation; TestAutoCorrections
<!-- AST_INDEX_END -->
