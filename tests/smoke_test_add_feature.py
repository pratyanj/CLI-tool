"""Quick smoke test for add-feature and plugin system."""
from api_forge.config import ProjectConfig
from api_forge.generators import get_generator
from pathlib import Path
import tempfile

# Step 1: Generate a basic project
with tempfile.TemporaryDirectory() as tmp:
    config = ProjectConfig(name="testproject", output_dir=Path(tmp))
    gen = get_generator(config)
    gen.generate()

    project_dir = Path(tmp) / "testproject"

    # Step 2: Detect project
    from api_forge.features.injector import ProjectDetector, FeatureInjector

    detector = ProjectDetector(project_dir)
    info = detector.info
    print("\n=== Project Detection ===")
    print(f"Valid project: {info['is_valid']}")
    print(f"manage.py: {info['has_manage_py']}")
    print(f"Apps: {info['existing_apps']}")
    print(f"Docker: {info['has_docker']}")
    print(f"Celery: {info['has_celery']}")
    print(f"Swagger: {info['has_swagger']}")
    print(f"Deploy: {info['deploy_platform']}")

    # Step 3: Inject features
    injector = FeatureInjector(project_dir)

    print("\n=== Injecting Features ===")
    injector.add_docker()
    injector.add_celery()
    injector.add_github_actions()
    injector.add_deployment("heroku")
    injector.add_model_templates(["user_profile", "notification"])

    # Step 4: Verify
    print(f"\n=== Changes ({len(injector.changes)}) ===")
    for change in injector.changes:
        print(f"  {change}")

    print("\n=== Verify Files Exist ===")
    checks = [
        "Dockerfile", "docker-compose.yml", ".dockerignore",
        "config/celery.py", ".github/workflows/ci.yml",
        "Procfile", "runtime.txt", "app.json",
        "apps/accounts/models.py", "apps/notifications/views.py",
    ]
    all_ok = True
    for check in checks:
        exists = (project_dir / check).exists()
        symbol = "OK" if exists else "FAIL"
        print(f"  {symbol} {check}")
        if not exists:
            all_ok = False

    # Step 5: Test idempotency — injecting again should skip
    print("\n=== Idempotency Test (re-inject should skip) ===")
    injector2 = FeatureInjector(project_dir)
    injector2.add_docker()
    injector2.add_celery()
    injector2.add_github_actions()
    print(f"  Changes on re-inject: {len(injector2.changes)} (expected 0)")

    # Step 6: Plugin system
    print("\n=== Plugin System ===")
    from api_forge.plugins import get_plugin_manager
    manager = get_plugin_manager()
    summary = manager.summary()
    print(f"  Plugin groups: {summary}")
    print(f"  Has plugins: {manager.has_plugins}")

    if all_ok and len(injector2.changes) == 0:
        print("\n==> ALL CHECKS PASSED")
    else:
        print("\n==> SOME CHECKS FAILED")
